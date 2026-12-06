function run_piv_all(runsToDo, opts)
%RUN_PIV_ALL  PIV of every window S and W run of a session, with PIVlab's own engine
%(piv_FFTmulti) and identical settings for every run of a window.
%
%   run_piv_all([], 'Config', cfg, 'OutDir', out)        % every run in the config (finished: skipped)
%   run_piv_all("IS02_S", 'Config', cfg, 'OutDir', out)  % one run (or a string array of runs)
%
% cfg is the piv_config.csv written by src/experiment/piv_session.py (it prints the exact call);
% out defaults to piv_results_dir() (TRISO-CFD/experimental-results). Paths in the config may be
% absolute or relative to your home folder (the 2026-11-05 ~/piv_runs/piv_matlab config).
%
% Needs: MATLAB R2019b or newer, Image Processing Toolbox, and the PIVlab toolbox on the path
% (Add-On Explorer > PIVlab). Uses parfor if the Parallel Computing Toolbox is available.
%
% Inputs (per run, from the config):
%   S: background-subtracted, masked 4.17 ms frame pairs made by piv_prep.py --pairs
%      (00001.png + 00002.png = pair 1, ...), the run's mask and pairs.csv (true dt per pair).
%   W: raw pivcam export at stride 8 (frame_00000.png ...), consecutive frames paired
%      (1-2, 2-3, ...), dt per pair from timestamps.csv (sensor clock).
%
% Output, in OutDir:
%   <run>_piv.mat   x, y [px, image coords], x_mm, y_mm, U, V_up [mm/s, one page per pair;
%                   NaN = invalid or masked], t [s, pair center], dt [s], valid fraction per
%                   pair, roi, px_per_mm and every setting used.
% Then make_piv_maps (called at the end) adds the maps to each new <run>_piv.mat and writes
% <run>_mean.png, <run>_sum.png and piv_summary.csv. The default map is C26's: the magnitude of
% the time-mean velocity, |mean(U, V_up)|. See make_piv_maps for the definitions.
%
% Blank windows (S): a window with fewer than ~2 balls in either frame gives no vector (NaN), so
% empty parts of the tube are "no data", not zero speed.
%
% Image convention: x to the right, y downward (rows). V_up = -v, so positive V_up is upward.
% W is filmed through the 30-degree cone wall; Scale W was measured along the wall on the grid
% patch, so V_up in W is the along-wall component (no separate cos 30 correction needed).

arguments
    runsToDo string = string.empty
    opts.Config string = ""
    opts.OutDir string = ""
end
if opts.Config == ""
    error(['run_piv_all: pass ''Config'', <piv_config.csv>; src/experiment/piv_session.py writes it ' ...
           'and prints the full call.']);
end

% PIVlab's correlation function: piv_FFTmulti in releases, piv.piv_FFTmulti (+piv package) in
% the current source.
% The source version takes name-value arguments; releases take 18 positional ones.
if ~isempty(which('piv.piv_FFTmulti'))
    fftm = struct('f', @piv.piv_FFTmulti, 'namevalue', true);
elseif ~isempty(which('piv_FFTmulti'))
    fftm = struct('f', @piv_FFTmulti, 'namevalue', false);
    if nargin('piv_FFTmulti') ~= 18
        warning('piv_FFTmulti takes %d inputs, not 18; update PIVlab if the call fails.', nargin('piv_FFTmulti'));
    end
else
    error(['PIVlab is not on the MATLAB path. addpath(genpath(<PIVlab folder>)) ' ...
           '(the folder that contains PIVlab_GUI.m), then run again.']);
end

cfgFile = resolve_path(opts.Config);
cfg    = readtable(cfgFile, 'TextType', 'string', 'Delimiter', ',');
outdir = opts.OutDir; if outdir == "", outdir = string(piv_results_dir()); end
outdir = resolve_path(outdir);
if ~exist(outdir, 'dir'), mkdir(outdir); end
if ~isempty(runsToDo)
    missing = setdiff(runsToDo, cfg.run);
    if ~isempty(missing), error('run_piv_all: %s not in %s.', strjoin(missing, ', '), cfgFile); end
    cfg = cfg(ismember(cfg.run, runsToDo), :);
end

% ---- settings (same for every run of a window) -------------------------------------------
P.S = struct( ...
    'IA', 128, 'passes', 3, 'int2', 64, 'int3', 48, 'int4', 32, ...   % final window 48 px (~3.7 mm), step 24 px
    'clahe', true, 'clahe_px', 64, 'highpass', false, 'highpass_px', 15, ...  % frames are already background-subtracted
    'max_disp_px', 40, 'std_thresh', 7, 'med_thresh', 3, 'med_eps', 0.15, ...
    'particle_level', 25, 'min_particle_px', 100);  % a window needs >= 100 px brighter than 25 (~2 balls) in both frames
P.W = struct( ...
    'IA', 128, 'passes', 2, 'int2', 64, 'int3', 32, 'int4', 32, ...   % final window 64 px (~1.8 mm), step 32 px
    'clahe', true, 'clahe_px', 64, 'highpass', true, 'highpass_px', 15, ...   % raw frames: high-pass removes uneven light
    'max_disp_px', 12, 'std_thresh', 7, 'med_thresh', 3, 'med_eps', 0.15, ... % < half the ~29 px ball lattice spacing at the wall
    'particle_level', 0, 'min_particle_px', 0);     % the bed always fills the wall window
common = struct('subpix', 1, 'imdeform', '*linear', 'repeat', 0, 'mask_auto', 0, ...
                'linear_corr', 0, 'corr_mat', 0, 'repeat_last', 0, 'delta_diff_min', 0.025);

usePar = false;
try
    usePar = license('test', 'Distrib_Computing_Toolbox') && ~isempty(ver('parallel'));
catch
end
if usePar, fprintf('Parallel Computing Toolbox found: using parfor.\n'); end

processed = strings(0, 1);
for r = 1:height(cfg)
    run = cfg.run(r); win = cfg.window(r); s = P.(char(win));
    matfile = fullfile(outdir, run + "_piv.mat");
    if exist(matfile, 'file')
        fprintf('%s: already done (%s), skipped. Delete that file to redo it.\n', run, matfile);
        continue
    end
    folder = resolve_path(cfg.frames_folder(r));
    scale  = cfg.px_per_mm(r);                     % px/mm
    t0 = tic;

    % ---- pairs, dt and mask ----------------------------------------------------------------
    if win == "S"
        pt = readtable(resolve_path(cfg.dt_file(r)));
        fa = fullfile(folder, string(pt.file_a)); fb = fullfile(folder, string(pt.file_b));
        dt = pt.dt_ms / 1000;  tc = (pt.t_a_s + pt.t_b_s) / 2;
        mask = imread(resolve_path(cfg.mask_file(r)));
        if size(mask, 3) > 1, mask = mask(:, :, 1); end
        mask = mask > 127;                                     % true = masked (not analysed)
        [rr, cc] = find(~mask);                                % ROI = bounding box of the open area
        roi = [min(cc), min(rr), max(cc) - min(cc) + 1, max(rr) - min(rr) + 1];
    else
        d  = dir(fullfile(folder, 'frame_*.png')); names = sort(string({d.name}));
        ts = readtable(resolve_path(cfg.dt_file(r)));
        tns = double(ts.sensor_timestamp_ns);
        fa = fullfile(folder, names(1:end-1)); fb = fullfile(folder, names(2:end));
        dt = diff(tns) / 1e9;  tc = ((tns(1:end-1) + tns(2:end)) / 2 - tns(1)) / 1e9;
        info = imfinfo(fa(1)); mask = false(info.Height, info.Width);
        roi = str2double(split(strtrim(cfg.roi_xywh(r))))';
    end
    n = numel(fa);
    fprintf('%s (%s): %d pairs, ROI [%d %d %d %d], %.3f px/mm ...\n', run, win, n, roi, scale);

    % ---- first pair sets the grid ----------------------------------------------------------
    [x, y, u1, v1] = one_pair(fftm, fa(1), fb(1), s, common, mask, roi);
    [ny, nx] = size(u1);
    U = nan(ny, nx, n, 'single'); V = U;
    U(:, :, 1) = u1; V(:, :, 1) = v1;

    if usePar
        parfor k = 2:n
            [~, ~, uk, vk] = one_pair(fftm, fa(k), fb(k), s, common, mask, roi);
            U(:, :, k) = uk; V(:, :, k) = vk;
        end
    else
        for k = 2:n
            [~, ~, uk, vk] = one_pair(fftm, fa(k), fb(k), s, common, mask, roi);
            U(:, :, k) = uk; V(:, :, k) = vk;
            if mod(k, 200) == 0, fprintf('   %d / %d pairs (%.0f s)\n', k, n, toc(t0)); end
        end
    end

    % ---- px/pair -> mm/s, y up ------------------------------------------------------------
    f = reshape(single(1 ./ (scale * dt)), 1, 1, []);
    U = U .* f;  V_up = -V .* f;  clear V
    inside = any(~isnan(U), 3);                                  % windows that are ever valid (not masked)
    nin = max(1, nnz(inside));
    valid = squeeze(sum(sum(~isnan(U) & inside, 1), 2)) / nin;   % valid fraction per pair, inside the open area
    x_mm = (x - roi(1)) / scale; y_mm = (y - roi(2)) / scale;   % from the ROI's top-left corner
    t = tc; settings = s; settings_common = common; px_per_mm = scale; %#ok<NASGU>
    notes = cfg.notes(r); %#ok<NASGU>
    save(matfile, 'run', 'win', 'x', 'y', 'x_mm', 'y_mm', 'U', 'V_up', 't', 'dt', 'valid', ...
         'roi', 'px_per_mm', 'settings', 'settings_common', 'notes', ...
         '-v7');   % v7: readable by MATLAB and by Python (scipy.io.loadmat)
    processed(end + 1) = run; %#ok<AGROW>
    fprintf('%s done: %.0f %% valid vectors (%.0f s)\n', run, 100 * mean(valid), toc(t0));
end

% Maps (C26 definitions) and piv_summary.csv, made in one place for every run.
if ~isempty(processed), make_piv_maps(outdir, processed, 'Config', cfgFile); end
end

% ============================================================================================
function [x, y, u, v] = one_pair(fftm, fa, fb, s, c, mask, roi)
% PIV of one image pair with piv_FFTmulti, then validation. u, v in px per pair; NaN = invalid.
A0 = imread(fa); B0 = imread(fb);
A = prep(A0, s); B = prep(B0, s);
if fftm.namevalue
    [x, y, u, v, typevector] = fftm.f('image1', A, 'image2', B, 'interrogationarea', s.IA, ...
        'step', s.IA / 2, 'subpixfinder', c.subpix, 'mask_inpt', mask, 'roi_inpt', roi, ...
        'passes', s.passes, 'int2', s.int2, 'int3', s.int3, 'int4', s.int4, ...
        'imdeform', c.imdeform, 'repeat', c.repeat, 'mask_auto', c.mask_auto, ...
        'do_linear_correlation', c.linear_corr, 'do_correlation_matrices', c.corr_mat, ...
        'repeat_last_pass', c.repeat_last, 'delta_diff_min', c.delta_diff_min);
else
    [x, y, u, v, typevector] = fftm.f(A, B, s.IA, s.IA / 2, c.subpix, mask, roi, s.passes, ...
        s.int2, s.int3, s.int4, c.imdeform, c.repeat, c.mask_auto, c.linear_corr, c.corr_mat, ...
        c.repeat_last, c.delta_diff_min);
end
u(typevector == 0) = NaN; v(typevector == 0) = NaN;          % masked windows
if s.min_particle_px > 0                                      % blank windows: no balls -> no data, not zero
    win = s.int2; if s.passes >= 3, win = s.int3; end; if s.passes >= 4, win = s.int4; end
    blank = boxcount(A0 > s.particle_level, x, y, win) < s.min_particle_px | ...
            boxcount(B0 > s.particle_level, x, y, win) < s.min_particle_px;
    u(blank) = NaN; v(blank) = NaN;
end
bad = hypot(u, v) > s.max_disp_px;                            % velocity limit
u(bad) = NaN; v(bad) = NaN;
for comp = 1:2                                                % global std filter
    w = u; if comp == 2, w = v; end
    m = mean(w(:), 'omitnan'); sd = std(w(:), 'omitnan');
    bad = abs(w - m) > s.std_thresh * sd;
    u(bad) = NaN; v(bad) = NaN;
end
bad = medtest(u, s.med_thresh, s.med_eps) | medtest(v, s.med_thresh, s.med_eps);  % local median
u(bad) = NaN; v(bad) = NaN;
u = single(u); v = single(v);
end

function c = boxcount(bw, x, y, w)
% Number of true pixels of bw in the w x w window centred on each vector position (x, y).
if size(bw, 3) > 1, bw = bw(:, :, 1); end
[H, Wd] = size(bw);
ii = zeros(H + 1, Wd + 1); ii(2:end, 2:end) = cumsum(cumsum(double(bw), 1), 2);
h = w / 2;
r1 = min(max(round(y - h) + 1, 1), H); r2 = min(max(round(y + h), 1), H);
c1 = min(max(round(x - h) + 1, 1), Wd); c2 = min(max(round(x + h), 1), Wd);
L = @(r, c) sub2ind(size(ii), r, c);
c = ii(L(r2 + 1, c2 + 1)) - ii(L(r1, c2 + 1)) - ii(L(r2 + 1, c1)) + ii(L(r1, c1));
end

function I = prep(I, s)
% PIVlab-style preprocessing: optional high-pass, then CLAHE. Returns uint8.
if size(I, 3) > 1, I = rgb2gray(I); end
if s.highpass
    f = double(I);
    f = f - imgaussfilt(f, s.highpass_px);
    I = im2uint8(mat2gray(f));
end
if s.clahe
    tiles = max(2, round(size(I) / s.clahe_px));
    I = adapthisteq(I, 'NumTiles', tiles, 'ClipLimit', 0.01);
end
end

function bad = medtest(w, thr, epsv)
% Normalized median test (Westerweel & Scarano 2005) on the 8 neighbours.
[ny, nx] = size(w); p = nan(ny + 2, nx + 2); p(2:end-1, 2:end-1) = w;
nb = zeros(ny, nx, 8); k = 0;
for dy = -1:1
    for dx = -1:1
        if dy == 0 && dx == 0, continue; end
        k = k + 1; nb(:, :, k) = p((2:end-1) + dy, (2:end-1) + dx);
    end
end
med = median(nb, 3, 'omitnan');
res = median(abs(nb - med), 3, 'omitnan');
nvalid = sum(~isnan(nb), 3);
bad = (abs(w - med) ./ (res + epsv) > thr) & nvalid >= 3;
end
