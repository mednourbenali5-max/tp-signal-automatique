function generate_slx_TP3(outdir)
%GENERATE_SLX_TP3  Construit les deux modeles Simulink du TP3.
%   TP3_II_boucle_echantillonnee.slx : e(t) -> Sum -> BOZ(T) -> K -> 1/(s+1), retour unitaire
%   TP3_III_reservoir.slx            : consigne 2 m -> Sum -> BOZ(T) -> K -> 12.5/(50s+1)
%   Le Zero-Order Hold place apres le comparateur realise l'echantillonneur et le
%   bloqueur d'ordre zero des figures 3.1 et 3.2 (C = K est un gain statique).
%
%   generate_slx_TP3           % modeles crees dans le dossier de ce fichier
%   generate_slx_TP3(dossier)  % modeles crees dans le dossier indique

ici = fileparts(mfilename('fullpath'));
addpath(fullfile(ici, '..', 'commun'));
if nargin < 1
    outdir = ici;
end
boucle('TP3_II_boucle_echantillonnee', 'K = 1;\nT = 0.5;\ncons = 1;', '1', '[1 1]', ...
       'sortie_tp3', '10', outdir);
boucle('TP3_III_reservoir', 'K = 0.5;\nT = 5;\ncons = 2;', '12.5', '[50 1]', ...
       'hauteur', '150', outdir);
end

function boucle(mdl, params, num, den, var, tfin, outdir)
preparer_modele(mdl, outdir);
params = sprintf(params);
set_param(mdl, 'PreLoadFcn', params);
evalin('base', params);
add_block('simulink/Sources/Step', [mdl '/Step'], ...
    'Time', '0', 'Before', '0', 'After', 'cons', 'Position', [30 70 60 100]);
add_block('simulink/Math Operations/Sum', [mdl '/Sum'], ...
    'IconShape', 'round', 'Inputs', '|+-', 'Position', [110 75 130 95]);
add_block('simulink/Discrete/Zero-Order Hold', [mdl '/Zero-Order Hold'], ...
    'SampleTime', 'T', 'Position', [170 70 205 100]);
add_block('simulink/Math Operations/Gain', [mdl '/Gain K'], ...
    'Gain', 'K', 'Position', [240 70 280 100]);
add_block('simulink/Continuous/Transfer Fcn', [mdl '/Transfer Fcn'], ...
    'Numerator', num, 'Denominator', den, 'Position', [320 65 400 105]);
add_block('simulink/Signal Routing/Mux', [mdl '/Mux'], ...
    'Inputs', '2', 'Position', [470 45 475 125]);
add_block('simulink/Sinks/Scope', [mdl '/Scope'], 'Position', [520 70 550 100]);
add_block('simulink/Sinks/To Workspace', [mdl '/To Workspace'], ...
    'VariableName', var, 'SaveFormat', 'Timeseries', 'Position', [520 140 590 160]);
add_line(mdl, 'Step/1', 'Sum/1', 'autorouting', 'on');
add_line(mdl, 'Sum/1', 'Zero-Order Hold/1', 'autorouting', 'on');
add_line(mdl, 'Zero-Order Hold/1', 'Gain K/1', 'autorouting', 'on');
add_line(mdl, 'Gain K/1', 'Transfer Fcn/1', 'autorouting', 'on');
add_line(mdl, 'Transfer Fcn/1', 'Sum/2', 'autorouting', 'on');      % retour unitaire
add_line(mdl, 'Transfer Fcn/1', 'Mux/1', 'autorouting', 'on');
add_line(mdl, 'Step/1', 'Mux/2', 'autorouting', 'on');
add_line(mdl, 'Mux/1', 'Scope/1', 'autorouting', 'on');
add_line(mdl, 'Mux/1', 'To Workspace/1', 'autorouting', 'on');
set_param(mdl, 'StopTime', tfin, 'Solver', 'ode45', 'MaxStep', '0.01', ...
    'ReturnWorkspaceOutputs', 'on');
terminer_modele(mdl, outdir);
end
