function generate_slx_TP1(outdir)
%GENERATE_SLX_TP1  Construit TP1_premier_ordre.slx (figure 1.6 du fascicule).
%   Step -> Sum (+ -) -> Transfer Fcn num/den -> Mux -> Scope, retour unitaire,
%   avec G(s) = 9/(s+9). Les parametres sont declares dans le callback
%   PreLoadFcn du modele (comme sur la figure 1.5 du fascicule) :
%       A = 1 (valeur finale du Step), num = 9, den = [1 9].
%   Une sortie To Workspace (sortie_tp1 : [y, consigne]) permet l'exploitation
%   par script (voir TP1_premier_ordre.m).
%
%   generate_slx_TP1           % modele cree dans le dossier de ce fichier
%   generate_slx_TP1(dossier)  % modele cree dans le dossier indique

ici = fileparts(mfilename('fullpath'));
addpath(fullfile(ici, '..', 'commun'));
if nargin < 1
    outdir = ici;
end
mdl = 'TP1_premier_ordre';
preparer_modele(mdl, outdir);

params = sprintf('A = 1;\nnum = 9;\nden = [1 9];');
set_param(mdl, 'PreLoadFcn', params);
evalin('base', params);

add_block('simulink/Sources/Step', [mdl '/Step'], ...
    'Time', '1', 'Before', '0', 'After', 'A', 'Position', [30 70 60 100]);
add_block('simulink/Math Operations/Sum', [mdl '/Sum'], ...
    'IconShape', 'round', 'Inputs', '|+-', 'Position', [120 75 140 95]);
add_block('simulink/Continuous/Transfer Fcn', [mdl '/Transfer Fcn'], ...
    'Numerator', 'num', 'Denominator', 'den', 'Position', [180 65 260 105]);
add_block('simulink/Signal Routing/Mux', [mdl '/Mux'], ...
    'Inputs', '2', 'Position', [350 45 355 125]);
add_block('simulink/Sinks/Scope', [mdl '/Scope'], 'Position', [400 70 430 100]);
add_block('simulink/Sinks/To Workspace', [mdl '/To Workspace'], ...
    'VariableName', 'sortie_tp1', 'SaveFormat', 'Timeseries', 'Position', [400 140 470 160]);

add_line(mdl, 'Step/1', 'Sum/1', 'autorouting', 'on');
add_line(mdl, 'Sum/1', 'Transfer Fcn/1', 'autorouting', 'on');
add_line(mdl, 'Transfer Fcn/1', 'Mux/1', 'autorouting', 'on');
add_line(mdl, 'Transfer Fcn/1', 'Sum/2', 'autorouting', 'on');   % retour unitaire
add_line(mdl, 'Step/1', 'Mux/2', 'autorouting', 'on');
add_line(mdl, 'Mux/1', 'Scope/1', 'autorouting', 'on');
add_line(mdl, 'Mux/1', 'To Workspace/1', 'autorouting', 'on');

set_param(mdl, 'StopTime', '10', 'Solver', 'ode45', 'MaxStep', '1e-3', ...
    'ReturnWorkspaceOutputs', 'on');
terminer_modele(mdl, outdir);
end
