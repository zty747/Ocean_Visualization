function generate_mmap_outputs()
%GENERATE_MMAP_OUTPUTS Create combined and single-panel m_map figures.

root_dir = fileparts(fileparts(mfilename('fullpath')));
addpath(fullfile(root_dir, 'third_party', 'm_map'));
addpath(fullfile(root_dir, 'matlab'));

nc_path = fullfile(root_dir, 'data', 'processed', 'myHYCOM.nc');
figure_dir = fullfile(root_dir, 'figures');
if ~exist(figure_dir, 'dir')
    mkdir(figure_dir);
end

overview_jpg = fullfile(figure_dir, 'myHYCOM_overview_m_map.jpg');
overview_pdf = fullfile(figure_dir, 'myHYCOM_overview_m_map.pdf');

panel_specs = build_panel_specs(figure_dir);
[lon_grid, lat_grid, bathymetry, time_label, fields, u_surface, v_surface] = load_plot_data(nc_path);

export_overview_figure(overview_jpg, overview_pdf, panel_specs, lon_grid, lat_grid, fields, u_surface, v_surface, bathymetry, time_label);
export_single_figures(panel_specs, lon_grid, lat_grid, fields, u_surface, v_surface, bathymetry, time_label);

fprintf('[m_map] Saved %s\n', overview_jpg);
fprintf('[m_map] Saved %s\n', overview_pdf);
for i = 1:numel(panel_specs)
    fprintf('[m_map] Saved %s\n', panel_specs(i).jpg_path);
    fprintf('[m_map] Saved %s\n', panel_specs(i).pdf_path);
end
end


function panel_specs = build_panel_specs(figure_dir)
panel_specs(1).overview_title = '(a) Mean Sea Surface Height';
panel_specs(1).single_title = 'Mean Sea Surface Height';
panel_specs(1).colorbar_label = 'm';
panel_specs(1).cmap = blue_red_colormap(256);
panel_specs(1).symmetric = true;
panel_specs(1).add_key = true;
panel_specs(1).jpg_path = fullfile(figure_dir, 'myHYCOM_zeta_m_map.jpg');
panel_specs(1).pdf_path = fullfile(figure_dir, 'myHYCOM_zeta_m_map.pdf');

panel_specs(2).overview_title = '(b) Mean Surface Temperature';
panel_specs(2).single_title = 'Mean Surface Temperature';
panel_specs(2).colorbar_label = 'degC';
panel_specs(2).cmap = turbo(256);
panel_specs(2).symmetric = false;
panel_specs(2).add_key = false;
panel_specs(2).jpg_path = fullfile(figure_dir, 'myHYCOM_temp_m_map.jpg');
panel_specs(2).pdf_path = fullfile(figure_dir, 'myHYCOM_temp_m_map.pdf');

panel_specs(3).overview_title = '(c) Mean Surface Salinity';
panel_specs(3).single_title = 'Mean Surface Salinity';
panel_specs(3).colorbar_label = 'psu';
panel_specs(3).cmap = parula(256);
panel_specs(3).symmetric = false;
panel_specs(3).add_key = false;
panel_specs(3).jpg_path = fullfile(figure_dir, 'myHYCOM_salt_m_map.jpg');
panel_specs(3).pdf_path = fullfile(figure_dir, 'myHYCOM_salt_m_map.pdf');

panel_specs(4).overview_title = '(d) Mean Surface Density';
panel_specs(4).single_title = 'Mean Surface Density';
panel_specs(4).colorbar_label = 'kg/m^3';
panel_specs(4).cmap = gray(256);
panel_specs(4).symmetric = false;
panel_specs(4).add_key = false;
panel_specs(4).jpg_path = fullfile(figure_dir, 'myHYCOM_density_m_map.jpg');
panel_specs(4).pdf_path = fullfile(figure_dir, 'myHYCOM_density_m_map.pdf');
end


function [lon_grid, lat_grid, bathymetry, time_label, fields, u_surface, v_surface] = load_plot_data(nc_path)
lon = ncread(nc_path, 'lon');
lat = ncread(nc_path, 'lat');
depth = ncread(nc_path, 'depth');
time = ncread(nc_path, 'time');

zeta = ncread(nc_path, 'zeta');
temp = ncread(nc_path, 'temp');
salt = ncread(nc_path, 'salt');
u = ncread(nc_path, 'u');
v = ncread(nc_path, 'v');

zeta_mean = squeeze(mean(zeta, 3, 'omitnan'))';
temp_surface = squeeze(mean(temp(:, :, 1, :), 4, 'omitnan'))';
salt_surface = squeeze(mean(salt(:, :, 1, :), 4, 'omitnan'))';
u_surface = squeeze(mean(u(:, :, 1, :), 4, 'omitnan'))';
v_surface = squeeze(mean(v(:, :, 1, :), 4, 'omitnan'))';

rho_surface = compute_density_eos80(temp_surface, salt_surface);
bathymetry = compute_bathymetry(temp, depth)';

[lon_grid, lat_grid] = meshgrid(lon, lat);

start_time = datetime(2000, 1, 1, 0, 0, 0) + hours(time(1));
end_time = datetime(2000, 1, 1, 0, 0, 0) + hours(time(end));
time_label = sprintf('%s to %s (%d daily snapshots)', ...
    datestr(start_time, 'yyyy-mm-dd'), ...
    datestr(end_time, 'yyyy-mm-dd'), ...
    numel(time));

fields = {zeta_mean, temp_surface, salt_surface, rho_surface};
end


function export_overview_figure(jpg_path, pdf_path, panel_specs, lon_grid, lat_grid, fields, u_surface, v_surface, bathymetry, time_label)
fig = figure('Color', 'w', 'Position', [40, 40, 1550, 1150]);
tl = tiledlayout(2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');

for i = 1:numel(panel_specs)
    plot_panel(nexttile(tl), lon_grid, lat_grid, fields{i}, u_surface, v_surface, bathymetry, ...
        [119 125], [21 28], panel_specs(i).overview_title, panel_specs(i).colorbar_label, ...
        panel_specs(i).cmap, panel_specs(i).symmetric, panel_specs(i).add_key);
end

title(tl, { ...
    'HYCOM Surface Diagnostics with m\_map', ...
    ['East China Sea and Northeast Taiwan, ' time_label]}, ...
    'FontSize', 14, 'FontWeight', 'bold');

exportgraphics(fig, jpg_path, 'Resolution', 400);
exportgraphics(fig, pdf_path, 'ContentType', 'image', 'Resolution', 400);
close(fig);
end


function export_single_figures(panel_specs, lon_grid, lat_grid, fields, u_surface, v_surface, bathymetry, time_label)
for i = 1:numel(panel_specs)
    fig = figure('Color', 'w', 'Position', [80, 80, 1180, 820]);
    ax = axes('Parent', fig, 'Position', [0.07, 0.10, 0.78, 0.80]);

    plot_panel(ax, lon_grid, lat_grid, fields{i}, u_surface, v_surface, bathymetry, ...
        [119 125], [21 28], panel_specs(i).single_title, panel_specs(i).colorbar_label, ...
        panel_specs(i).cmap, panel_specs(i).symmetric, panel_specs(i).add_key);

    exportgraphics(fig, panel_specs(i).jpg_path, 'Resolution', 400);
    exportgraphics(fig, panel_specs(i).pdf_path, 'ContentType', 'image', 'Resolution', 400);
    close(fig);
end
end


function plot_panel(ax, lon_grid, lat_grid, field, u_field, v_field, bathymetry, lon_lim, lat_lim, title_text, cb_label, cmap, symmetric, add_key)
axes(ax); %#ok<LAXES>
field = double(field);
u_field = double(u_field);
v_field = double(v_field);
ocean_mask = isfinite(field);

m_proj('mercator', 'lon', lon_lim, 'lat', lat_lim);
hp = m_pcolor(lon_grid, lat_grid, field);
set(hp, 'EdgeColor', 'none');
shading flat;
hold on;

clim = robust_limits(field, symmetric);
caxis(clim);
colormap(ax, cmap);

contour_levels = [200 1000 3000];
max_bathymetry = max(bathymetry(:), [], 'omitnan');
contour_levels = contour_levels(contour_levels <= max_bathymetry);
if ~isempty(contour_levels)
    [cs, h] = m_contour(lon_grid, lat_grid, bathymetry, contour_levels, ...
        'Color', [0.33 0.43 0.55], 'LineWidth', 0.85);
    clabel(cs, h, 'FontSize', 8, 'Color', [0.33 0.43 0.55]);
end

m_coast('patch', [0.86 0.83 0.77], 'edgecolor', [0.28 0.28 0.28], 'linewidth', 1.0);

step = 6;
lon_sub = lon_grid(1:step:end, 1:step:end);
lat_sub = lat_grid(1:step:end, 1:step:end);
u_sub = u_field(1:step:end, 1:step:end);
v_sub = v_field(1:step:end, 1:step:end);
mask_sub = ocean_mask(1:step:end, 1:step:end) & isfinite(u_sub) & isfinite(v_sub);

m_quiver(lon_sub(mask_sub), lat_sub(mask_sub), u_sub(mask_sub), v_sub(mask_sub), 1.3, ...
    'Color', [0.12 0.12 0.12], 'LineWidth', 0.9, 'MaxHeadSize', 1.4);

if add_key
    m_quiver(123.9, 27.65, 1, 0, 0, 'Color', [0.05 0.05 0.05], 'LineWidth', 1.3, 'MaxHeadSize', 1.8);
    m_text(124.25, 27.68, '1 m/s', 'FontSize', 10, 'FontWeight', 'bold', 'Color', [0.05 0.05 0.05]);
end

m_grid('box', 'fancy', 'tickdir', 'out', 'fontsize', 10, ...
    'fontname', 'Times New Roman', 'linestyle', 'none', ...
    'xtick', lon_lim(1):1:lon_lim(2), 'ytick', lat_lim(1):1:lat_lim(2));
title(title_text, 'FontSize', 12, 'FontWeight', 'bold');

cb = colorbar('eastoutside');
cb.Label.String = cb_label;
cb.FontSize = 9;
hold off;
end


function bathymetry = compute_bathymetry(temp, depth)
valid = any(isfinite(temp), 4);
depth_grid = reshape(double(depth), 1, 1, []);
bathymetry = squeeze(max(depth_grid .* double(valid), [], 3));
ocean_mask = squeeze(any(valid, 3));
bathymetry(~ocean_mask) = NaN;
end


function clim = robust_limits(field, symmetric)
finite_values = field(isfinite(field));
if isempty(finite_values)
    clim = [0 1];
    return;
end

prc = prctile(finite_values, [2 98]);
if symmetric
    bound = max(abs(prc));
    clim = [-bound bound];
else
    if abs(diff(prc)) < 1e-12
        prc = prc + [-1 1];
    end
    clim = prc;
end
end


function cmap = blue_red_colormap(n)
if nargin < 1
    n = 256;
end
half = floor(n / 2);
blue = [linspace(0.12, 1.0, half)', linspace(0.35, 1.0, half)', ones(half, 1)];
red = [ones(n - half, 1), linspace(1.0, 0.2, n - half)', linspace(1.0, 0.2, n - half)'];
cmap = [blue; red];
end
