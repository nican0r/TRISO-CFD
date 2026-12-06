function d = piv_results_dir()
%PIV_RESULTS_DIR  Default results folder: TRISO-CFD/experimental-results, found from this file's
%place in the repo (src/experiment/matlab), so it follows the repo wherever it is cloned.
here = fileparts(mfilename('fullpath'));
d = fullfile(fileparts(fileparts(fileparts(here))), 'experimental-results');
end
