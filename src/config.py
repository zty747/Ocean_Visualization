from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
FIGURE_DIR = ROOT_DIR / "figures"
DOC_DIR = ROOT_DIR / "docs"
MATLAB_DIR = ROOT_DIR / "matlab"
THIRD_PARTY_DIR = ROOT_DIR / "third_party"


@dataclass(frozen=True)
class StudyConfig:
    region_name: str = "East China Sea and northeast Taiwan"
    west: float = 119.0
    east: float = 125.0
    south: float = 21.0
    north: float = 28.0
    start_time: str = "2018-07-01T00:00:00Z"
    end_time: str = "2018-07-04T00:00:00Z"
    time_stride: int = 1
    horiz_stride: int = 1
    dataset_id: str = "GLBu0.08/expt_91.2"

    @property
    def time_summary(self) -> str:
        return "2018-07-01 to 2018-07-04"


CONFIG = StudyConfig()


DOWNLOAD_SPECS = {
    "ssh": {
        "service_path": "ssh",
        "variables": ["surf_el"],
        "output_path": RAW_DIR / "hycom_ssh.nc",
    },
    "ts3z": {
        "service_path": "ts3z",
        "variables": ["water_temp", "salinity"],
        "output_path": RAW_DIR / "hycom_ts3z.nc",
    },
    "uv3z": {
        "service_path": "uv3z",
        "variables": ["water_u", "water_v"],
        "output_path": RAW_DIR / "hycom_uv3z.nc",
    },
}


MERGED_OUTPUT = PROCESSED_DIR / "myHYCOM.nc"
JPEG_OUTPUT = FIGURE_DIR / "myHYCOM_overview.jpg"
PDF_OUTPUT = FIGURE_DIR / "myHYCOM_overview.pdf"
MMAP_JPEG_OUTPUT = FIGURE_DIR / "myHYCOM_overview_m_map.jpg"
MMAP_PDF_OUTPUT = FIGURE_DIR / "myHYCOM_overview_m_map.pdf"
MMAP_ZETA_JPEG_OUTPUT = FIGURE_DIR / "myHYCOM_zeta_m_map.jpg"
MMAP_ZETA_PDF_OUTPUT = FIGURE_DIR / "myHYCOM_zeta_m_map.pdf"
MMAP_TEMP_JPEG_OUTPUT = FIGURE_DIR / "myHYCOM_temp_m_map.jpg"
MMAP_TEMP_PDF_OUTPUT = FIGURE_DIR / "myHYCOM_temp_m_map.pdf"
MMAP_SALT_JPEG_OUTPUT = FIGURE_DIR / "myHYCOM_salt_m_map.jpg"
MMAP_SALT_PDF_OUTPUT = FIGURE_DIR / "myHYCOM_salt_m_map.pdf"
MMAP_DENSITY_JPEG_OUTPUT = FIGURE_DIR / "myHYCOM_density_m_map.jpg"
MMAP_DENSITY_PDF_OUTPUT = FIGURE_DIR / "myHYCOM_density_m_map.pdf"
EOS80_FORMULA_OUTPUT = FIGURE_DIR / "eos80_formula_card.png"
DOCX_OUTPUT = DOC_DIR / "HYCOM_course_report.docx"
PPTX_OUTPUT = DOC_DIR / "HYCOM_course_presentation.pptx"
SPEECH_SCRIPT_OUTPUT = DOC_DIR / "HYCOM_presentation_script.md"
