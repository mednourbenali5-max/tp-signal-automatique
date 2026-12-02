function run_all_generate_slx(executer_analyses)
%RUN_ALL_GENERATE_SLX  Genere les 8 modeles Simulink des TP1 a TP4 (automatique echantillonnee).
%   run_all_generate_slx          % cree les fichiers .slx dans TP1 ... TP4
%   run_all_generate_slx(true)    % puis execute les 4 scripts d'analyse (figures, stepinfo)
%
%   En ligne de commande (sans interface) :
%     matlab -batch "cd('automatique-echantillonnee'); run_all_generate_slx"
%
%   Toolboxes : Simulink, Control System Toolbox.

if nargin < 1
    executer_analyses = false;
end
racine = fileparts(mfilename('fullpath'));
addpath(fullfile(racine, 'commun'));
tps = {'TP1', 'TP2', 'TP3', 'TP4'};
for k = 1:numel(tps)
    d = fullfile(racine, tps{k});
    addpath(d);
    feval(['generate_slx_' tps{k}], d);
end
fprintf('\nModeles generes :\n');
liste = dir(fullfile(racine, 'TP*', '*.slx'));
for k = 1:numel(liste)
    fprintf('  %s\n', fullfile(liste(k).folder, liste(k).name));
end

if executer_analyses
    scripts = {'TP1_premier_ordre', 'TP2_discretisation', 'TP3_stabilite_precision', 'TP4_PID'};
    for k = 1:numel(scripts)
        fprintf('\n===== %s =====\n', scripts{k});
        % execution dans l'espace de travail de base : les "clear" des scripts
        % n'effacent pas les variables de cette fonction
        evalin('base', sprintf('run(''%s'')', fullfile(racine, tps{k}, [scripts{k} '.m'])));
    end
end
end
