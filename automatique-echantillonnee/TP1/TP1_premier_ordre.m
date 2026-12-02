%% TP1 : Initialisation a MATLAB Simulink - systeme du premier ordre
% Automatique echantillonnee - compte rendu TP1 (voir pages/ae-tp1.html)
% Objectif : construire le schema bloc de la figure 1.6 (Step, Sum, Transfer Fcn,
% Mux, Scope) pour G(s) = 9/(s+9) en retour unitaire, puis etudier l'effet de la
% valeur finale du Step. Toolbox : Control System, Simulink.
clear; close all; clc;
dossier = fileparts(which('TP1_premier_ordre.m'));
if isempty(dossier), dossier = pwd; end
addpath(dossier, fullfile(dossier, '..', 'commun'));

%% III-1 Schema bloc et fonction de transfert en boucle fermee
G = tf(9, [1 9])               % boucle ouverte : gain 1, tau = 1/9 s
F = feedback(G, 1)             % retour unitaire : F(s) = 9/(s + 18)
K_BF = dcgain(F)               % gain statique en boucle fermee : 0.5
tau  = -1/pole(F)              % constante de temps : 1/18 s = 55.6 ms
t5   = -log(0.05)*tau          % temps de reponse a 5 % (environ 3 tau)
info = stepinfo(F)             % montee 10-90 %, etablissement 2 %, depassement

mdl = 'TP1_premier_ordre';
if ~exist(fullfile(dossier, [mdl '.slx']), 'file')
    generate_slx_TP1(dossier);
end
load_system(fullfile(dossier, [mdl '.slx']));   % PreLoadFcn : A = 1, num = 9, den = [1 9]
out = sim(mdl);
s = out.sortie_tp1;                             % colonnes : [sortie y, consigne]
figure(1)
subplot(1,2,1)
plot(s.Time, s.Data(:,2), 'r', s.Time, s.Data(:,1), 'b'); grid on
axis([0 10 -0.05 1.1]); xlabel('t (s)')
legend('Step (consigne)', 'Transfer Fcn (sortie)', 'Location', 'east')
title('Scope : A = 1, echelon a t = 1 s')
subplot(1,2,2)
plot(s.Time, s.Data(:,2), 'r', s.Time, s.Data(:,1), 'b'); grid on
axis([0.9 1.45 -0.05 1.1]); xlabel('t (s)')
title('Zoom : tau = 1/18 s = 55,6 ms')

%% III-2 Variation de la valeur finale du Step
amps = [0.5 1 2 5];
figure(2)
for k = 1:numel(amps)
    in  = Simulink.SimulationInput(mdl);
    in  = in.setVariable('A', amps(k));         % valeur finale du bloc Step
    out = sim(in);
    s   = out.sortie_tp1;
    y   = s.Data(:,1);
    subplot(1,2,1); plot(s.Time, y); hold on
    subplot(1,2,2); plot(s.Time, y/amps(k)); hold on
    fprintf('A = %4.1f : y_final = %.4f, erreur statique = %.4f\n', ...
            amps(k), y(end), amps(k) - y(end));
end
subplot(1,2,1); hold off; grid on; xlim([0.9 1.45]); xlabel('t (s)'); title('Sortie y(t)')
legend('A = 0.5', 'A = 1', 'A = 2', 'A = 5', 'Location', 'northwest')
subplot(1,2,2); hold off; grid on; xlim([0.9 1.45]); xlabel('t (s)')
title('Sortie normalisee y(t)/A')

% Verification par la theorie : les indicateurs temporels ne dependent pas de A
for k = 1:numel(amps)
    i5 = stepinfo(amps(k)*F, 'SettlingTimeThreshold', 0.05);
    i2 = stepinfo(amps(k)*F);
    fprintf('A = %4.1f : montee %.4f s, etablissement 2 %% %.4f s, 5 %% %.4f s\n', ...
            amps(k), i2.RiseTime, i2.SettlingTime, i5.SettlingTime);
end

%% Complement - boucle ouverte et boucle fermee
figure(3)
step(G, 'r--', F, 'b', 0.8); grid on
legend('boucle ouverte G(s) = 9/(s+9)', 'boucle fermee F(s) = 9/(s+18)', 'Location', 'east')
title('Effet du retour unitaire : plus rapide, mais erreur statique de 50 %')
