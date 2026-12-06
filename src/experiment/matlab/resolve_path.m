function p = resolve_path(p)
%RESOLVE_PATH  Absolute path: absolute paths and ~/... are kept (~ expanded); anything else is
%taken as relative to the home folder (as in the 2026-11-05 config).
p = string(p);
home = string(java.lang.System.getProperty('user.home'));
if startsWith(p, "~")
    p = home + extractAfter(p, 1);
elseif ~(startsWith(p, "/") || ~isempty(regexp(p, '^[A-Za-z]:[\\/]', 'once')))
    p = string(fullfile(home, p));
end
end
