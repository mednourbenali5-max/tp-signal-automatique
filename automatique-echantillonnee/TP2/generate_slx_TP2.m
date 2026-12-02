function generate_slx_TP2(outdir)
%GENERATE_SLX_TP2  Construit les trois modeles Simulink du TP2.
%   TP2_II_BOZ_sinus.slx          : Sine Wave (1 rad/s) -> Zero-Order Hold (T) -> Scope
%   TP2_III_premier_ordre_BOZ.slx : G(s) = 9/(s+9) avec BOZ, bloc Zero-Pole, G(z) (c2d)
%   TP2_IV_MCC.slx                : moteur a courant continu avec et sans BOZ
%
%   generate_slx_TP2           % modeles crees dans le dossier de ce fichier
%   generate_slx_TP2(dossier)  % modeles crees dans le dossier indique

ici = fileparts(mfilename('fullpath'));
addpath(fullfile(ici, '..', 'commun'));
if nargin < 1
    outdir = ici;
end
modele_boz_sinus(outdir);
modele_premier_ordre(outdir);
modele_mcc(outdir);
end

% ------------------------------------------------------------------ partie II
function modele_boz_sinus(outdir)
mdl = 'TP2_II_BOZ_sinus';
preparer_modele(mdl, outdir);
params = 'T = 0.5;';
set_param(mdl, 'PreLoadFcn', params);
evalin('base', params);
add_block('simulink/Sources/Sine Wave', [mdl '/Sine Wave'], ...
    'Amplitude', '1', 'Frequency', '1', 'Phase', '0', 'SampleTime', '0', ...
    'Position', [30 70 60 100]);
add_block('simulink/Discrete/Zero-Order Hold', [mdl '/Zero-Order Hold'], ...
    'SampleTime', 'T', 'Position', [130 70 165 100]);
add_block('simulink/Signal Routing/Mux', [mdl '/Mux'], ...
    'Inputs', '2', 'Position', [250 50 255 140]);
add_block('simulink/Sinks/Scope', [mdl '/Scope'], 'Position', [300 80 330 110]);
add_block('simulink/Sinks/To Workspace', [mdl '/To Workspace'], ...
    'VariableName', 'sortie_boz', 'SaveFormat', 'Timeseries', 'Position', [300 150 370 170]);
add_line(mdl, 'Sine Wave/1', 'Zero-Order Hold/1', 'autorouting', 'on');
add_line(mdl, 'Zero-Order Hold/1', 'Mux/1', 'autorouting', 'on');
add_line(mdl, 'Sine Wave/1', 'Mux/2', 'autorouting', 'on');
add_line(mdl, 'Mux/1', 'Scope/1', 'autorouting', 'on');
add_line(mdl, 'Mux/1', 'To Workspace/1', 'autorouting', 'on');
set_param(mdl, 'StopTime', '20', 'Solver', 'ode45', 'MaxStep', '0.01', ...
    'ReturnWorkspaceOutputs', 'on');
terminer_modele(mdl, outdir);
end

% ------------------------------------------------------------------ partie III
function modele_premier_ordre(outdir)
mdl = 'TP2_III_premier_ordre_BOZ';
preparer_modele(mdl, outdir);
params = sprintf(['T = 0.05;\n' ...
    '[numz, denz] = tfdata(c2d(tf(9, [1 9]), T, ''zoh''), ''v'');']);
set_param(mdl, 'PreLoadFcn', params);
evalin('base', params);
add_block('simulink/Sources/Step', [mdl '/Step'], ...
    'Time', '0', 'Before', '0', 'After', '1', 'Position', [30 140 60 170]);
add_block('simulink/Discrete/Zero-Order Hold', [mdl '/Zero-Order Hold'], ...
    'SampleTime', 'T', 'Position', [130 40 165 70]);
add_block('simulink/Continuous/Transfer Fcn', [mdl '/Transfer Fcn'], ...
    'Numerator', '9', 'Denominator', '[1 9]', 'Position', [220 35 300 75]);
add_block('simulink/Continuous/Zero-Pole', [mdl '/Zero-Pole'], ...
    'Zeros', '[]', 'Poles', '[-9]', 'Gain', '9', 'Position', [220 135 300 175]);
add_block('simulink/Discrete/Discrete Transfer Fcn', [mdl '/G(z)'], ...
    'Numerator', 'numz', 'Denominator', 'denz', 'SampleTime', 'T', ...
    'Position', [220 235 300 275]);
add_block('simulink/Signal Routing/Mux', [mdl '/Mux'], ...
    'Inputs', '3', 'Position', [400 40 405 270]);
add_block('simulink/Sinks/Scope', [mdl '/Scope'], 'Position', [450 140 480 170]);
add_block('simulink/Sinks/To Workspace', [mdl '/To Workspace'], ...
    'VariableName', 'sortie_c2d', 'SaveFormat', 'Timeseries', 'Position', [450 220 520 240]);
add_line(mdl, 'Step/1', 'Zero-Order Hold/1', 'autorouting', 'on');
add_line(mdl, 'Zero-Order Hold/1', 'Transfer Fcn/1', 'autorouting', 'on');
add_line(mdl, 'Step/1', 'Zero-Pole/1', 'autorouting', 'on');
add_line(mdl, 'Step/1', 'G(z)/1', 'autorouting', 'on');
add_line(mdl, 'Transfer Fcn/1', 'Mux/1', 'autorouting', 'on');
add_line(mdl, 'Zero-Pole/1', 'Mux/2', 'autorouting', 'on');
add_line(mdl, 'G(z)/1', 'Mux/3', 'autorouting', 'on');
add_line(mdl, 'Mux/1', 'Scope/1', 'autorouting', 'on');
add_line(mdl, 'Mux/1', 'To Workspace/1', 'autorouting', 'on');
set_param(mdl, 'StopTime', '0.8', 'Solver', 'ode45', 'MaxStep', '1e-3', ...
    'ReturnWorkspaceOutputs', 'on');
terminer_modele(mdl, outdir);
end

% ------------------------------------------------------------------ partie IV
function modele_mcc(outdir)
mdl = 'TP2_IV_MCC';
preparer_modele(mdl, outdir);
params = sprintf(['L = 0.011;    %% inductance (H)\nR = 0.8;      %% resistance (ohm)\n' ...
    'J = 0.2;      %% inertie (kg.m^2)\nf = 1e-2;     %% frottement visqueux (N.m.s/rad)\n' ...
    'kem = 1.91;   %% constante de f.e.m. (V.s/rad)\nkc = 1.91;    %% constante de couple (N.m/A)\n' ...
    'U = 200;      %% tension (V)\nCr = 0;       %% couple resistant (N.m)\n' ...
    'tCr = 0.2;    %% instant d''application de Cr (s)\nT = 0.01;     %% periode du BOZ (s)']);
set_param(mdl, 'PreLoadFcn', params);
evalin('base', params);
add_block('simulink/Sources/Step', [mdl '/Step U'], ...
    'Time', '0', 'Before', '0', 'After', 'U', 'Position', [30 70 60 100]);
add_block('simulink/Discrete/Zero-Order Hold', [mdl '/Zero-Order Hold'], ...
    'SampleTime', 'T', 'Position', [110 70 145 100]);
ajouter_mcc(mdl, 'MCC avec BOZ', [200 60 280 110]);
ajouter_mcc(mdl, 'MCC sans BOZ', [200 160 280 210]);
add_block('simulink/Signal Routing/Mux', [mdl '/Mux'], ...
    'Inputs', '2', 'Position', [360 60 365 210]);
add_block('simulink/Sinks/Scope', [mdl '/Scope'], 'Position', [410 120 440 150]);
add_block('simulink/Sinks/To Workspace', [mdl '/To Workspace'], ...
    'VariableName', 'omega', 'SaveFormat', 'Timeseries', 'Position', [410 200 480 220]);
add_block('simulink/Sinks/To Workspace', [mdl '/Courant'], ...
    'VariableName', 'courant', 'SaveFormat', 'Timeseries', 'Position', [360 250 430 270]);
add_line(mdl, 'Step U/1', 'Zero-Order Hold/1', 'autorouting', 'on');
add_line(mdl, 'Zero-Order Hold/1', 'MCC avec BOZ/1', 'autorouting', 'on');
add_line(mdl, 'Step U/1', 'MCC sans BOZ/1', 'autorouting', 'on');
add_line(mdl, 'MCC avec BOZ/1', 'Mux/1', 'autorouting', 'on');
add_line(mdl, 'MCC sans BOZ/1', 'Mux/2', 'autorouting', 'on');
add_line(mdl, 'MCC sans BOZ/2', 'Courant/1', 'autorouting', 'on');
add_line(mdl, 'Mux/1', 'Scope/1', 'autorouting', 'on');
add_line(mdl, 'Mux/1', 'To Workspace/1', 'autorouting', 'on');
add_block('simulink/Sinks/Terminator', [mdl '/Terminator'], 'Position', [330 95 340 105]);
add_line(mdl, 'MCC avec BOZ/2', 'Terminator/1', 'autorouting', 'on');
set_param(mdl, 'StopTime', '0.3', 'Solver', 'ode45', 'MaxStep', '1e-4', ...
    'ReturnWorkspaceOutputs', 'on');
terminer_modele(mdl, outdir);
end
