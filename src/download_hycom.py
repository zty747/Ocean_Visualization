from __future__ import annotations

import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import netCDF4 as nc
import numpy as np
import requests
import urllib3

from config import CONFIG, DOWNLOAD_SPECS, MERGED_OUTPUT, RAW_DIR

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


BASE_NCSS_URL = "https://ncss.hycom.org/thredds/ncss/grid"
MAX_RETRIES = 12
SLEEP_SECONDS = 3


def ensure_directories() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    MERGED_OUTPUT.parent.mkdir(parents=True, exist_ok=True)


def reset_proxy_env() -> None:
    # The local shell injects a proxy that is not always available.
    for key in ["HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"]:
        os.environ[key] = ""


def build_ncss_url(service_path: str, variables: Iterable[str]) -> str:
    variable_text = ",".join(variables)
    return (
        f"{BASE_NCSS_URL}/{CONFIG.dataset_id}/{service_path}"
        f"?var={variable_text}"
        f"&north={CONFIG.north}"
        f"&south={CONFIG.south}"
        f"&west={CONFIG.west}"
        f"&east={CONFIG.east}"
        f"&horizStride={CONFIG.horiz_stride}"
        f"&time_start={CONFIG.start_time}"
        f"&time_end={CONFIG.end_time}"
        f"&timeStride={CONFIG.time_stride}"
        "&addLatLon=true"
        "&accept=netcdf4"
    )


def download_file(url: str, output_path: Path) -> None:
    last_error: Exception | None = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.get(url, timeout=240, verify=False)
            response.raise_for_status()
            content_type = response.headers.get("content-type", "")

            if "html" in content_type or "xml" in content_type or response.content.startswith(b"<!"):
                preview = response.text[:400]
                raise RuntimeError(f"HYCOM returned a non-NetCDF response on attempt {attempt}: {preview}")

            output_path.write_bytes(response.content)
            print(f"[download] Saved {output_path.name} on attempt {attempt}")
            return
        except Exception as exc:
            last_error = exc
            print(f"[download] Attempt {attempt}/{MAX_RETRIES} failed for {output_path.name}: {exc}")
            time.sleep(SLEEP_SECONDS)

    raise RuntimeError(f"Failed to download {output_path.name}") from last_error


def as_float_array(variable: nc.Variable) -> np.ndarray:
    values = variable[:]
    if np.ma.isMaskedArray(values):
        values = values.filled(np.nan)
    return np.asarray(values, dtype=np.float32)


def write_coordinate_variable(
    dataset: nc.Dataset,
    name: str,
    values: np.ndarray,
    dimensions: tuple[str, ...],
    *,
    long_name: str,
    units: str,
    standard_name: str | None = None,
) -> None:
    variable = dataset.createVariable(name, "f4", dimensions)
    variable[:] = values.astype(np.float32)
    variable.long_name = long_name
    variable.units = units
    if standard_name:
        variable.standard_name = standard_name


def write_data_variable(
    dataset: nc.Dataset,
    name: str,
    values: np.ndarray,
    dimensions: tuple[str, ...],
    *,
    long_name: str,
    units: str,
    standard_name: str | None = None,
) -> None:
    variable = dataset.createVariable(
        name,
        "f4",
        dimensions,
        zlib=True,
        complevel=1,
        fill_value=np.float32(np.nan),
    )
    variable[:] = values.astype(np.float32)
    variable.long_name = long_name
    variable.units = units
    variable.coordinates = "time depth lat lon" if "depth" in dimensions else "time lat lon"
    if standard_name:
        variable.standard_name = standard_name


def merge_components() -> None:
    ssh_source = nc.Dataset(DOWNLOAD_SPECS["ssh"]["output_path"])
    ts_source = nc.Dataset(DOWNLOAD_SPECS["ts3z"]["output_path"])
    uv_source = nc.Dataset(DOWNLOAD_SPECS["uv3z"]["output_path"])

    try:
        time_values = as_float_array(ssh_source.variables["time"])
        lat_values = as_float_array(ssh_source.variables["lat"])
        lon_values = as_float_array(ssh_source.variables["lon"])
        depth_values = as_float_array(ts_source.variables["depth"])

        zeta = as_float_array(ssh_source.variables["surf_el"])
        temp = as_float_array(ts_source.variables["water_temp"])
        salt = as_float_array(ts_source.variables["salinity"])
        u = as_float_array(uv_source.variables["water_u"])
        v = as_float_array(uv_source.variables["water_v"])

        with nc.Dataset(MERGED_OUTPUT, "w", format="NETCDF4") as target:
            target.createDimension("time", time_values.size)
            target.createDimension("depth", depth_values.size)
            target.createDimension("lat", lat_values.size)
            target.createDimension("lon", lon_values.size)

            time_var = target.createVariable("time", "f8", ("time",))
            time_var[:] = time_values.astype(np.float64)
            time_var.long_name = "time"
            time_var.units = getattr(ssh_source.variables["time"], "units", "hours since 2000-01-01 00:00:00")
            if hasattr(ssh_source.variables["time"], "calendar"):
                time_var.calendar = ssh_source.variables["time"].calendar

            write_coordinate_variable(
                target,
                "depth",
                depth_values,
                ("depth",),
                long_name="depth below sea surface",
                units="m",
                standard_name="depth",
            )
            write_coordinate_variable(
                target,
                "lat",
                lat_values,
                ("lat",),
                long_name="latitude",
                units="degrees_north",
                standard_name="latitude",
            )
            write_coordinate_variable(
                target,
                "lon",
                lon_values,
                ("lon",),
                long_name="longitude",
                units="degrees_east",
                standard_name="longitude",
            )

            write_data_variable(
                target,
                "zeta",
                zeta,
                ("time", "lat", "lon"),
                long_name="sea surface elevation",
                units="m",
                standard_name="sea_surface_height_above_geoid",
            )
            write_data_variable(
                target,
                "temp",
                temp,
                ("time", "depth", "lat", "lon"),
                long_name="seawater temperature",
                units="degC",
                standard_name="sea_water_temperature",
            )
            write_data_variable(
                target,
                "salt",
                salt,
                ("time", "depth", "lat", "lon"),
                long_name="seawater salinity",
                units="psu",
                standard_name="sea_water_salinity",
            )
            write_data_variable(
                target,
                "u",
                u,
                ("time", "depth", "lat", "lon"),
                long_name="eastward seawater velocity",
                units="m s-1",
                standard_name="eastward_sea_water_velocity",
            )
            write_data_variable(
                target,
                "v",
                v,
                ("time", "depth", "lat", "lon"),
                long_name="northward seawater velocity",
                units="m s-1",
                standard_name="northward_sea_water_velocity",
            )

            target.title = "HYCOM subset for East China Sea and northeast Taiwan"
            target.summary = (
                "HYCOM GLBu0.08/expt_91.2 subset merged from NCSS downloads. "
                "Variables were renamed to match the homework requirement."
            )
            target.source = f"https://tds.hycom.org/thredds/catalogs/{CONFIG.dataset_id}.html"
            target.history = f"{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')} merged by download_hycom.py"
            target.region_name = CONFIG.region_name
            target.lon_bounds = f"{CONFIG.west}, {CONFIG.east}"
            target.lat_bounds = f"{CONFIG.south}, {CONFIG.north}"
            target.time_coverage = f"{CONFIG.start_time} to {CONFIG.end_time}"

        print(f"[merge] Wrote merged file to {MERGED_OUTPUT}")
    finally:
        ssh_source.close()
        ts_source.close()
        uv_source.close()


def main() -> None:
    ensure_directories()
    reset_proxy_env()

    for spec in DOWNLOAD_SPECS.values():
        url = build_ncss_url(spec["service_path"], spec["variables"])
        download_file(url, spec["output_path"])

    merge_components()


if __name__ == "__main__":
    main()
