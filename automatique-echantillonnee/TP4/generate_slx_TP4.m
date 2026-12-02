function generate_slx_TP4(outdir)
%GENERATE_SLX_TP4  Construit les deux modeles Simulink du TP4 (regulateur PID).
%   TP4_III_reservoir_PID.slx : consigne 2 m -> Sum -> PID Controller -> 12.5/(50s+1)
%   TP4_IV_MCC_PID.slx        : consigne 10 rad/s -> Sum -> PID Controller -> MCC
%   Bloc PID Controller en forme parallele : P + I/s + D*N*s/(s + N).
%   Pour la configuration "sans PID", prendre kp = 1, ki = 0, kd = 0 (gain unitaire).
%
%   generate_slx_TP4           % modeles crees dans le dossier de ce fichier
%   generate_slx_TP4(dossier)  % modeles crees dans le dossier indique

ici = fileparts(mfilename('fullpath'));
addpath(fullfile(ici, '..', 'commun'));
if nargin < 1
    outdir = ici;
end
modele_reservoir(outdir);
modele_mcc(outdir);
end

function modele_reservoir(outdir)
mdl = 'TP4_III_reservoir_PID';
preparer_modele(mdl, outdir);
params = sprintf('kp = 4;\nki = 0.08;\nkd = 0;\nNf = 100;\ncons = 2;');
set_param(mdl, 'PreLoadFcn', params);
evalin('base', params);
add_block('simulink/Sources/Step', [mdl '/Step'], ...
    'Time', '0', 'Before', '0', 'After', 'cons', 'Position', [30 70 60 100]);
add_block('simulink/Math Operations/Sum', [mdl '/Sum'], ...
    'IconShape', 'round', 'Inputs', '|+-', 'Position', [110 75 130 95]);
add_block('simulink/Continuous/PID Controller', [mdl '/PID Controller'], ...
    'P', 'kp', 'I', 'ki', 'D', 'kd', 'N', 'Nf', 'Position', [170 65 240 105]);
add_block('simulink/Continuous/Transfer Fcn', [mdl '/Reservoir'], ...
    'Numerator', '12.5', 'Denominator', '[50 1]', 'Position', [290 65 370 105]);
add_block('simulink/Signal Routing/Mux', [mdl '/Mux'], ...
    'Inputs', '2', 'Position', [440 45 445 125]);
add_block('simulink/Sinks/Scope', [mdl '/Scope'], 'Position', [490 70 520 100]);
add_block('simulink/Sinks/To Workspace', [mdl '/To Workspace'], ...
    'VariableName', 'hauteur', 'SaveFormat', 'Timeseries', 'Position', [490 140 560 160]);
add_block('simulink/Sinks/To Workspace', [mdl '/Commande'], ...
    'VariableName', 'debit', 'SaveFormat', 'Timeseries', 'Position', [290 160 360 180]);
add_line(mdl, 'Step/1', 'Sum/1', 'autorouting', 'on');
add_line(mdl, 'Sum/1', 'PID Controller/1', 'autorouting', 'on');
add_line(mdl, 'PID Controller/1', 'Reservoir/1', 'autorouting', 'on');
add_line(mdl, 'PID Controller/1', 'Commande/1', 'autorouting', 'on');
add_line(mdl, 'Reservoir/1', 'Sum/2', 'autorouting', 'on');
add_line(mdl, 'Reservoir/1', 'Mux/1', 'autorouting', 'on');
add_line(mdl, 'Step/1', 'Mux/2', 'autorouting', 'on');
add_line(mdl, 'Mux/1', 'Scope/1', 'autorouting', 'on');
add_line(mdl, 'Mux/1', 'To Workspace/1', 'autorouting', 'on');
set_param(mdl, 'StopTime', '40', 'Solver', 'ode45', 'MaxStep', '0.01', ...
    'ReturnWorkspaceOutputs', 'on');
terminer_modele(mdl, outdir);
end

function modele_mcc(outdir)
mdl = 'TP4_IV_MCC_PID';
preparer_modele(mdl, outdir);
params = sprintf(['L = 0.011;    %% inductance (H) ; le tableau 4.1 indique 0.011 mH\n' ...
    'R = 0.8;\nJ = 0.2;\nf = 1e-2;\nkem = 1.91;\nkc = 1.91;\n' ...
    'Wref = 10;    %% consigne de vitesse (rad/s)\n' ...
    'Cr = 0;       %% couple resistant (N.m), applique a tCr\ntCr = 0.4;\n' ...
    'kp = 2;\nki = 60;\nkd = 0.02;\nNf = 100;']);
set_param(mdl, 'PreLoadFcn', params);
evalin('base', params);
add_block('simulink/Sources/Step', [mdl '/Consigne'], ...
    'Time', '0', 'Before', '0', 'After', 'Wref', 'Position', [30 70 60 100]);
add_block('simulink/Math Operations/Sum', [mdl '/Sum'], ...
    'IconShape', 'round', 'Inputs', '|+-', 'Position', [110 75 130 95]);
add_block('simulink/Continuous/PID Controller', [mdl '/PID Controller'], ...
    'P', 'kp', 'I', 'ki', 'D', 'kd', 'N', 'Nf', 'Position', [170 65 240 105]);
ajouter_mcc(mdl, 'MCC', [290 60 370 110]);
add_block('simulink/Signal Routing/Mux', [mdl '/Mux'], ...
    'Inputs', '2', 'Position', [450 45 455 125]);
add_block('simulink/Sinks/Scope', [mdl '/Scope'], 'Position', [500 70 530 100]);
add_block('simulink/Sinks/To Workspace', [mdl '/To Workspace'], ...
    'VariableName', 'vitesse', 'SaveFormat', 'Timeseries', 'Position', [500 140 570 160]);
add_block('simulink/Sinks/To Workspace', [mdl '/Tension'], ...
    'VariableName', 'tension', 'SaveFormat', 'Timeseries', 'Position', [290 160 360 180]);
add_block('simulink/Sinks/Terminator', [mdl '/Terminator'], 'Position', [420 100 430 110]);
add_line(mdl, 'Consigne/1', 'Sum/1', 'autorouting', 'on');
add_line(mdl, 'Sum/1', 'PID Controller/1', 'autorouting', 'on');
add_line(mdl, 'PID Controller/1', 'MCC/1', 'autorouting', 'on');
add_line(mdl, 'PID Controller/1', 'Tension/1', 'autorouting', 'on');
add_line(mdl, 'MCC/1', 'Sum/2', 'autorouting', 'on');
add_line(mdl, 'MCC/1', 'Mux/1', 'autorouting', 'on');
add_line(mdl, 'MCC/2', 'Terminator/1', 'autorouting', 'on');
add_line(mdl, 'Consigne/1', 'Mux/2', 'autorouting', 'on');
add_line(mdl, 'Mux/1', 'Scope/1', 'autorouting', 'on');
add_line(mdl, 'Mux/1', 'To Workspace/1', 'autorouting', 'on');
set_param(mdl, 'StopTime', '0.8', 'Solver', 'ode45', 'MaxStep', '1e-4', ...
    'ReturnWorkspaceOutputs', 'on');
terminer_modele(mdl, outdir);
end
