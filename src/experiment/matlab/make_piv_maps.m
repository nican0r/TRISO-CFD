function make_piv_maps(resultsDir, runs, opts)
%MAKE_PIV_MAPS  Time-averaged velocity maps from the PIV vectors saved by run_piv_all, using the
%definitions of Conry et al. (2026), Nucl. Eng. Des. 456, 115009 ("C26"), Section 3.1.
%
%   make_piv_maps(dir, [], 'Config', cfg)  % every <run>_piv.mat in dir ("" = piv_results_dir())
%   make_piv_maps(dir, ["MS01_S" "IS02_S"], 'Config', cfg)  % redraw only these runs (summary: all)
%   make_piv_maps(dir, [], 'Config', cfg, 'ClimS', [0 150])        % fixed window S color limits [mm/s]
%   make_piv_maps(dir, [], 'Config', cfg, 'EmptyWindows', "skip")  % override the gap handling
%
% cfg is the run config (src/experiment/piv_session.py's piv_config.csv, or the 2026-11-05
% ~/piv_runs/piv_matlab/piv_runs_config.csv): it gives each run's mask (the gap-filling area) and
% frames (the background of the PNGs). Without it, the gaps are filled over the cells that were
% ever valid and the PNGs have no background.
%
% run_piv_all calls this after it finishes, so the maps are always made the same way. It only
% reads the saved vectors, so it takes seconds and never reruns the PIV.
%
% Gaps. In the saved fields U, V_up [mm/s], a cell is NaN in a pair when it is masked, when its
% window held no balls (blank) or when validation rejected its vector. How the unmasked gaps
% enter the maps follows spout_map.empty_windows in TRISO-CFD/params/piv_c26.yaml, the setting
% the simulation-side PIV (src/post/piv_c26.py) uses, so both sides are processed alike:
%   interpolate  (current setting) every unmasked NaN cell of a pair is filled from its
%                neighbors in that pair by solving the discrete Laplace equation with the valid
%                vectors as boundary values (PIVlab's "interpolate missing data"; same scheme as
%                inpaint_nans in piv_c26.py, 4 neighbors, mask edges and grid edges closed).
%                Every unmasked cell then carries a vector in every pair that has any valid
%                vector in its part of the mask; pairs with none add nothing.
%   skip         gaps are left out: each cell is averaged over the pairs in which it was valid.
%   zero         not available here: the saved fields don't record which NaNs were blank windows
%                and which were rejected vectors, so blanks can't be set to 0 alone.
% The unmasked area comes from each run's mask (mask_file in piv_runs_config.csv), read at the
% vector positions as PIVlab does; W runs have no mask and use the whole grid.
%
% Maps, all from the gap-handled per-pair fields:
%   Mmean      |time-mean velocity| = hypot(mean(U), mean(V_up)), each mean over the pairs in
%              which that cell has a vector. DEFAULT MAP. This is C26's "mean vectors"
%              map (Fig. 4, Table 3): in the side view the spout region holds rising and
%              falling particles, whose velocities cancel in the mean, so the spout center reads
%              low and the annulus (falling particles only) reads high.
%   Ssum       sum over all pairs of the per-pair speed hypot(U, V_up); a pair in which the
%              cell has no vector adds 0.
%   Ssum_norm  Ssum / max(Ssum): C26's summed, max-normalized map (Fig. 5, Table 4), window S
%              only. C26 doesn't say whether speeds or vectors were summed. Summing vectors would
%              give the mean map times a constant, and the correlation coefficient ignores
%              constants, so Tables 3 and 4 would have the same CC; they don't (0.6817 vs
%              0.8600 at 10 slpm), so speeds were summed. This is our inference, not stated.
%   Smean      mean of the per-pair speed. The previous default; kept for reference only. It
%              doesn't cancel rising against falling particles, so it is NOT the paper's map.
%
% Writes, in resultsDir:
%   <run>_piv.mat   the fields above added (-append), plus Umean, Vmean_up, count (pairs with
%                   a vector after gap handling), count_valid (pairs with a measured vector),
%                   empty_windows and map_definitions (text). U and V_up are never changed.
%   <run>_mean.png  Mmean with the mean vectors (cells with a vector in < MinValidFrac of pairs
%                   hidden).
%   <run>_sum.png   Ssum_norm (window S only).
%   piv_summary.csv rewritten from every <run>_piv.mat: pairs, valid %, and the median and
%                   95th percentile of Mmean and of Smean over cells with a vector in > 50 %
%                   of pairs.
%
% Comparison window (window S). If spout_window.csv (made by src/experiment/piv_session.py)
% lists the run, the maps are also resampled onto the simulation's spout-map window: across the
% column from -R_c to +R_c about the measured axis (rotated by the phone's roll) and from the
% measured bed surface up H, on the digitized C26 Fig. 4 grid (grid_nrow x grid_ncol), the same
% window and grid src/post/piv_c26.py uses for the simulated maps. Cells with no experiment data
% (masked) are NaN. Written as
%   <run>_piv.mat      window: struct with Mmean, Ssum_norm (normalized over the window),
%                      U_ax / V_ax (mean velocity across / up the axis), s_mm (height above the bed
%                      surface, row 1 = bottom), t_mm (across, left wall to right wall), coverage
%   <run>_window_mean.csv  Mmean in m/s, top row first (as the simulation's c26_piv_map_*.csv)
%   <run>_window_sum.csv   Ssum_norm, top row first
%   <run>_window.png       both maps as panels like C26 Figs. 4 and 5
%
% Color limits are shared by every run of a window (99th percentile of Mmean over all runs,
% rounded up to 10 mm/s) so the maps can be compared by eye, unless ClimS / ClimW are given.

arguments
    resultsDir string = ""
    runs string = string.empty
    opts.ClimS double = []
    opts.ClimW double = []
    opts.MinValidFrac (1, 1) double = 0.2
    opts.EmptyWindows string = ""
    opts.Config string = ""
end

home = char(java.lang.System.getProperty('user.home'));
if isempty(resultsDir) || resultsDir == "", resultsDir = string(piv_results_dir()); end
resultsDir = resolve_path(resultsDir);
files = dir(fullfile(resultsDir, '*_piv.mat'));
if isempty(files), error('make_piv_maps: no *_piv.mat files in %s.', resultsDir); end
allRuns = erase(string({files.name}), "_piv.mat");
if isempty(runs)
    todo = allRuns;
else
    todo = allRuns(ismember(allRuns, runs));
    missing = setdiff(runs, allRuns);
    if ~isempty(missing), warning('make_piv_maps: no results for %s.', strjoin(missing, ', ')); end
end

gapMode = opts.EmptyWindows;
if gapMode == "", gapMode = empty_windows_setting(); end
if ~ismember(gapMode, ["interpolate" "skip"])
    error(['make_piv_maps: empty_windows "%s" is not supported here (use interpolate or skip; ' ...
           '"zero" needs blank windows told apart from rejected vectors, which U and V_up don''t ' ...
           'record).'], gapMode);
end
fprintf('Gap handling: %s\n', gapMode);

wtab = table();
wf = fullfile(resultsDir, 'spout_window.csv');
if exist(wf, 'file'), wtab = readtable(wf, 'TextType', 'string', 'Delimiter', ','); end

cfg = table();
if opts.Config ~= ""
    cfgFile = resolve_path(opts.Config);
    if ~exist(cfgFile, 'file'), error('make_piv_maps: config %s not found.', cfgFile); end
    cfg = readtable(cfgFile, 'TextType', 'string', 'Delimiter', ',');
else
    warning('make_piv_maps: no Config given; gaps are filled over the cells ever valid.');
end

defs = ['Gaps: ' char(gapMode) ' (spout_map.empty_windows, params/piv_c26.yaml). ' ...
        'Mmean = hypot(mean(U), mean(V_up)) (C26 Fig. 4 / Table 3, default); ' ...
        'Ssum = sum over pairs of hypot(U, V_up); Ssum_norm = Ssum / max(Ssum) ' ...
        '(C26 Fig. 5 / Table 4, summed speeds inferred); Smean = mean of per-pair speed ' ...
        '(previous default, reference only). Units mm/s; V_up positive upward.'];

% ---- pass 1: maps for every run (shared color limits and the summary need all of them) ----
R = struct('run', {}, 'win', {}, 'file', {}, 'n', {}, 'x', {}, 'y', {}, 'roi', {}, ...
           'Umean', {}, 'Vmean_up', {}, 'Mmean', {}, 'Ssum_norm', {}, 'count', {}, ...
           'valid', {}, 'Smean', {}, 'window', {});
for i = 1:numel(allRuns)
    f = fullfile(files(i).folder, files(i).name);
    d = load(f, 'win', 'U', 'V_up', 'x', 'y', 'roi', 'valid');
    U = double(d.U); V = double(d.V_up); n = size(U, 3);
    count_valid = sum(~isnan(U), 3);
    if gapMode == "interpolate"
        dom = open_cells(cfg, allRuns(i), home, d.x, d.y, count_valid);
        [U, V] = fill_gaps(U, V, dom);
    end
    count = sum(~isnan(U), 3);
    Umean = mean(U, 3, 'omitnan'); Vmean_up = mean(V, 3, 'omitnan');
    Mmean = hypot(Umean, Vmean_up);
    spd = hypot(U, V);
    Smean = mean(spd, 3, 'omitnan');
    Ssum = sum(spd, 3, 'omitnan'); Ssum(count == 0) = NaN;
    Ssum_norm = Ssum / max(Ssum(:));
    window = window_maps(wtab, allRuns(i), d.x, d.y, Umean, Vmean_up, Mmean, Ssum);
    if ismember(allRuns(i), todo)
        map_definitions = defs; empty_windows = char(gapMode); %#ok<NASGU>
        save(f, 'Umean', 'Vmean_up', 'Mmean', 'Ssum', 'Ssum_norm', 'Smean', 'count', ...
             'count_valid', 'empty_windows', 'map_definitions', 'window', '-append');
    end
    R(i) = struct('run', allRuns(i), 'win', string(d.win), 'file', f, 'n', n, 'x', d.x, ...
                  'y', d.y, 'roi', d.roi, 'Umean', Umean, 'Vmean_up', Vmean_up, 'Mmean', Mmean, ...
                  'Ssum_norm', Ssum_norm, 'count', count, 'valid', d.valid, 'Smean', Smean, ...
                  'window', window);
end

% ---- shared color limits per window ------------------------------------------------------
cLim.S = opts.ClimS; cLim.W = opts.ClimW;
for w = ["S" "W"]
    if ~isempty(cLim.(char(w))), continue, end
    hi = 0;
    for r = R([R.win] == w)
        v = sort(r.Mmean(r.count >= opts.MinValidFrac * r.n & ~isnan(r.Mmean)));
        if ~isempty(v), hi = max(hi, v(max(1, ceil(0.99 * numel(v))))); end
    end
    cLim.(char(w)) = [0, max(10, 10 * ceil(hi / 10))];
end

% ---- pass 2: figures for the requested runs ----------------------------------------------
for r = R(ismember([R.run], todo))
    bg = background_frame(cfg, r.run, home);
    M = r.Mmean; M(r.count < opts.MinValidFrac * r.n) = NaN;
    draw_map(fullfile(resultsDir, r.run + "_mean.png"), bg, r, M, cLim.(char(r.win)), ...
             '|time-mean velocity| (mm/s)', ...
             sprintf('%s: |mean velocity| over %d pairs (C26 Fig. 4 definition)', r.run, r.n), true);
    if r.win == "S"
        draw_map(fullfile(resultsDir, r.run + "_sum.png"), bg, r, r.Ssum_norm, [0 1], ...
                 'summed speed / max (-)', ...
                 sprintf('%s: summed speed over %d pairs, normalized (C26 Fig. 5)', r.run, r.n), false);
    end
    if ~isempty(r.window)
        write_window(resultsDir, r.run, r.window, cLim.S);
    end
    fprintf('%s: maps written (color limits %g-%g mm/s)\n', r.run, cLim.(char(r.win)));
end

% ---- summary of every run ----------------------------------------------------------------
sf = fullfile(resultsDir, 'piv_summary.csv');
fid = fopen(sf, 'w');
fprintf(fid, ['run,window,pairs,valid_pct,median_meanvel_mm_s,p95_meanvel_mm_s,' ...
              'median_speed_mm_s,p95_speed_mm_s,window_coverage_pct,window_median_meanvel_mm_s\n']);
for r = R
    good = r.count > 0.5 * r.n;
    [m1, p1] = med_p95(r.Mmean(good)); [m2, p2] = med_p95(r.Smean(good));
    cov = NaN; wm = NaN;
    if ~isempty(r.window), cov = 100 * r.window.coverage; wm = median(r.window.Mmean(:), 'omitnan'); end
    fprintf(fid, '%s,%s,%d,%.1f,%.2f,%.2f,%.2f,%.2f,%.1f,%.2f\n', r.run, r.win, r.n, ...
            100 * mean(r.valid), m1, p1, m2, p2, cov, wm);
end
fclose(fid);
fprintf('Summary written to %s\n', sf);
end

% ============================================================================================
function draw_map(png, bg, r, M, cl, cbLabel, ttl, withVectors)
fig = figure('Visible', 'off', 'Position', [100 100 700 900]);
ax = axes(fig);
if bg ~= ""
    I = imread(bg); if size(I, 3) > 1, I = rgb2gray(I); end
    imshow(repmat(mat2gray(I), [1 1 3]), 'Parent', ax);    % RGB, so the colormap doesn't recolor it
    hold(ax, 'on')
    h = imagesc(ax, r.x(1, :), r.y(:, 1), M);
else                                                       % frames not found: no background
    h = imagesc(ax, r.x(1, :), r.y(:, 1), M);
    hold(ax, 'on'); axis(ax, 'image'); set(ax, 'Color', 'k');
end
set(h, 'AlphaData', 0.75 * ~isnan(M));
if exist('turbo', 'file'), colormap(ax, turbo); else, colormap(ax, parula); end
caxis(ax, cl);
cb = colorbar(ax); cb.Label.String = cbLabel;
if withVectors
    q = 1:2:size(r.x, 1); p = 1:2:size(r.x, 2);
    quiver(ax, r.x(q, p), r.y(q, p), r.Umean(q, p), -r.Vmean_up(q, p), 1.5, 'w');
end
rectangle(ax, 'Position', r.roi, 'EdgeColor', 'y');
title(ax, ttl, 'Interpreter', 'none');
print(fig, char(png), '-dpng', '-r110'); close(fig);
end

function bg = background_frame(cfg, run, home)
% First frame of the run (as run_piv_all used), or "" if the frames can't be found.
bg = "";
if isempty(cfg) || ~ismember('run', cfg.Properties.VariableNames), return, end
k = find(cfg.run == run, 1);
if isempty(k), return, end
d = dir(fullfile(resolve_path(cfg.frames_folder(k)), '*.png'));
if isempty(d), return, end
names = sort(string({d.name}));
bg = string(fullfile(d(1).folder, names(1)));
end

function [m, p95] = med_p95(v)
v = sort(v(~isnan(v)));
if isempty(v), m = NaN; p95 = NaN; return, end
m = median(v); p95 = v(max(1, ceil(0.95 * numel(v))));
end

function gapMode = empty_windows_setting()
% spout_map.empty_windows from TRISO-CFD/params/piv_c26.yaml (the simulation side's setting).
yml = fullfile(fileparts(piv_results_dir()), 'params', 'piv_c26.yaml');
if ~exist(yml, 'file')
    error('make_piv_maps: %s not found; pass EmptyWindows= explicitly.', yml);
end
txt = fileread(yml);
k = regexp(txt, '^spout_map:', 'once', 'lineanchors');
tok = {};
if ~isempty(k)
    tok = regexp(txt(k:end), '^[ \t]+empty_windows:[ \t]*(\w+)', 'tokens', 'once', 'lineanchors');
end
if isempty(tok)
    error('make_piv_maps: spout_map.empty_windows not found in %s.', yml);
end
gapMode = string(tok{1});
end

function dom = open_cells(cfg, run, home, x, y, count_valid)
% Unmasked grid cells: the run's mask read at the vector positions (as PIVlab's typevector).
% A run listed without a mask file (W runs) has the whole grid open. Without a config entry, or if
% the listed mask can't be read, fall back to the cells that were ever valid.
dom = count_valid > 0;
if isempty(cfg) || ~ismember('mask_file', cfg.Properties.VariableNames), return, end
k = find(cfg.run == run, 1);
if isempty(k), return, end
dom = true(size(x));
if ismissing(cfg.mask_file(k)) || strtrim(cfg.mask_file(k)) == "", return, end
mf = resolve_path(cfg.mask_file(k));
if ~exist(mf, 'file')
    warning('make_piv_maps: %s not found; using the cells ever valid as the open area.', mf);
    dom = count_valid > 0; return
end
m = imread(mf); if size(m, 3) > 1, m = m(:, :, 1); end
r = min(max(round(y), 1), size(m, 1)); c = min(max(round(x), 1), size(m, 2));
dom = ~(m(sub2ind(size(m), r, c)) > 127);
end

function [U, V] = fill_gaps(U, V, dom)
% Fill every NaN of each pair inside dom by discrete Laplace interpolation from that pair's
% valid vectors (4 neighbors; cells outside dom or the grid are not neighbors). A connected part
% of dom with no valid vector in a pair stays NaN in that pair. Cells outside dom stay NaN.
cc = bwconncomp(dom, 4); lab = labelmatrix(cc);
for k = 1:size(U, 3)
    u = U(:, :, k); v = V(:, :, k);
    good = dom & ~isnan(u) & ~isnan(v);
    if ~any(good(:)), U(:, :, k) = NaN; V(:, :, k) = NaN; continue, end
    has = false(cc.NumObjects + 1, 1); has(double(lab(good)) + 1) = true;
    fill = dom & ~good & has(double(lab) + 1);
    u(~good) = NaN; v(~good) = NaN;
    if any(fill(:))
        F = laplace_solve(cat(3, u, v), fill, good);
        u(fill) = F(:, 1); v(fill) = F(:, 2);
    end
    U(:, :, k) = u; V(:, :, k) = v;
end
end

function F = laplace_solve(A, fill, known)
% Values at the fill cells (column-major order) solving: each fill cell = mean of its fill and
% known 4-neighbors, for each page of A.
[ny, nx, np] = size(A);
id = zeros(ny, nx); id(fill) = 1:nnz(fill);
[I, J] = find(fill); n = numel(I);
deg = zeros(n, 1); rhs = zeros(n, np); ri = []; ci = [];
for s = [-1 0; 1 0; 0 -1; 0 1]'
    I2 = I + s(1); J2 = J + s(2);
    in = I2 >= 1 & I2 <= ny & J2 >= 1 & J2 <= nx;
    lin = ones(n, 1); lin(in) = sub2ind([ny nx], I2(in), J2(in));
    isF = in & fill(lin); isK = in & known(lin);
    deg = deg + isF + isK;
    ri = [ri; find(isF)]; ci = [ci; id(lin(isF))]; %#ok<AGROW>
    for p = 1:np
        a = A(:, :, p);
        rhs(isK, p) = rhs(isK, p) + a(lin(isK));
    end
end
L = sparse([(1:n)'; ri], [(1:n)'; ci], [deg; -ones(numel(ri), 1)], n, n);
F = L \ rhs;
end

function w = window_maps(wtab, run, x, y, Umean, Vmean_up, Mmean, Ssum)
% Resample the maps onto the comparison window measured for this run (see the header).
w = [];
if isempty(wtab) || ~ismember('run', wtab.Properties.VariableNames), return, end
k = find(wtab.run == run, 1);
if isempty(k) || isnan(wtab.bed_surface_row(k)), return, end
t0 = wtab(k, :);
th = atan(t0.axis_a); sc = t0.px_per_mm; Rc = t0.R_c_mm; H = t0.H_mm;
nr = t0.grid_nrow; nc = t0.grid_ncol;
s_mm = ((1:nr)' - 0.5) * H / nr;                 % height above the bed surface, row 1 = bottom
t_mm = -Rc + ((1:nc) - 0.5) * 2 * Rc / nc;        % across the column, left wall to right wall
[T, S] = meshgrid(t_mm, s_mm);
y0 = t0.bed_surface_row; x0 = t0.axis_a * y0 + t0.axis_b;
xq = x0 + sc * (T * cos(th) - S * sin(th));       % image px (y down); the axis leans by th
yq = y0 - sc * (T * sin(th) + S * cos(th));
I = @(Z) interp2(x, y, Z, xq, yq, 'linear');      % NaN outside the data
w.Mmean = I(Mmean);
Ui = I(Umean); Vi = I(Vmean_up);
w.U_ax = Ui * cos(th) + Vi * sin(th);             % across the axis, to the right
w.V_ax = -Ui * sin(th) + Vi * cos(th);            % up the axis
sw = I(Ssum); w.Ssum_norm = sw / max(sw(:));
w.s_mm = s_mm; w.t_mm = t_mm; w.coverage = mean(~isnan(w.Mmean(:)));
w.bed_surface_row = y0; w.roll_deg = rad2deg(th); w.R_c_mm = Rc; w.H_mm = H;
end

function write_window(resultsDir, run, w, cl)
nc = numel(w.t_mm);
fmt = [repmat('%.5f,', 1, nc - 1) '%.5f\n'];
pairs = {'mean', w.Mmean / 1000, 'time-averaged particle velocity magnitude |mean velocity| [m/s]'; ...
         'sum', w.Ssum_norm, 'summed particle speed, normalized to its maximum in the window [-]'};
for j = 1:2
    fid = fopen(fullfile(resultsDir, run + "_window_" + pairs{j, 1} + ".csv"), 'w');
    fprintf(fid, '# %s, experiment PIV (make_piv_maps.m): %s\n', run, pairs{j, 3});
    fprintf(fid, ['# grid %d cols (left wall to right wall, %.2f mm each side of the axis) x %d rows ' ...
                  '(top row first, bottom row at the bed surface, %.2f mm tall); NaN = no data\n'], ...
            nc, w.R_c_mm, numel(w.s_mm), w.H_mm);
    fprintf(fid, fmt, flipud(pairs{j, 2})');
    fclose(fid);
end
fig = figure('Visible', 'off', 'Position', [100 100 900 420]);
ttl = {sprintf('%s: |mean velocity| (mm/s)', run), sprintf('%s: summed speed / max', run)};
Z = {w.Mmean, w.Ssum_norm}; L = {cl, [0 1]};
for j = 1:2
    ax = subplot(1, 2, j);
    h = imagesc(ax, w.t_mm, w.s_mm, Z{j}); set(ax, 'YDir', 'normal', 'Color', [0.2 0.2 0.2]);
    set(h, 'AlphaData', ~isnan(Z{j})); axis(ax, 'image');
    if exist('turbo', 'file'), colormap(ax, turbo); else, colormap(ax, jet); end
    caxis(ax, L{j}); colorbar(ax);
    xlabel(ax, 'across the column (mm)'); ylabel(ax, 'above the bed surface (mm)');
    title(ax, ttl{j}, 'Interpreter', 'none');
end
sgtitle(fig, sprintf('Comparison window: %.1f x %.1f mm, %.0f %% covered by data (grey = masked)', ...
        2 * w.R_c_mm, w.H_mm, 100 * w.coverage));
print(fig, char(fullfile(resultsDir, run + "_window.png")), '-dpng', '-r110'); close(fig);
end

