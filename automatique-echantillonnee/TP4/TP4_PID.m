%% TP4 : Asservissement des systemes continus par regulateur PID
% Automatique echantillonnee - compte rendu TP4 (voir pages/ae-tp4.html)
% Objectif : regler kp, ki, kd pour le reservoir (consigne 2 m) et pour la vitesse
% du MCC (consigne 10 rad/s), et mesurer erreur statique, temps de reponse et
% depassement avec Simulink et stepinfo. Toolbox : Control System, Simulink.
% Le bloc PID Controller (forme parallele, filtre N) equivaut a pid(kp,ki,kd,1/N).
clear; close all; clc;
dossier = fileparts(which('TP4_PID.m'));
if isempty(dossier), dossier = pwd; end
addpath(dossier, fullfile(dossier, '..', 'commun'));
if ~exist(fullfile(dossier, 'TP4_IV_MCC_PID.slx'), 'file')
    generate_slx_TP4(dossier);
end
Nf = 100;                                      % filtre de la derivee (bloc PID)

%% III-1 Reservoir sans et avec regulateur PID (Simulink)
G = tf(12.5, [50 1]);                          % H(s)/Qe(s)
cons = 2;                                      % consigne (m)
mdl = 'TP4_III_reservoir_PID';
load_system(fullfile(dossier, [mdl '.slx']));  % PreLoadFcn : kp = 4, ki = 0.08, kd = 0
in0 = Simulink.SimulationInput(mdl);           % "sans PID" : gain unitaire
in0 = in0.setVariable('kp', 1); in0 = in0.setVariable('ki', 0); in0 = in0.setVariable('kd', 0);
out0 = sim(in0);
out1 = sim(mdl);
figure(1)
subplot(1,2,1)
plot(out0.hauteur.Time, out0.hauteur.Data(:,1), 'r--', ...
     out1.hauteur.Time, out1.hauteur.Data(:,1), 'b'); grid on
yline(cons, 'k:'); xlabel('t (s)'); ylabel('H (m)')
legend('sans PID', 'avec PI : kp = 4, ki = 0,08', 'Location', 'southeast'); title('Hauteur H(t)')
subplot(1,2,2)
plot(out0.debit.Time, out0.debit.Data, 'r--', out1.debit.Time, out1.debit.Data, 'b'); grid on
xlabel('t (s)'); ylabel('Qe'); title('Debit de commande Qe(t)')
% Boucle ouverte (aucune regulation) : H tend vers 12.5*2 = 25 m > 20 m (debordement)
figure(2); step(cons*G, 400); grid on; yline(20, 'k--'); title('Boucle ouverte, Qe = 2')

%% III-2 et III-3 Variation des gains kp, ki, kd et effet de chaque action
jeux = {[0.5 0 0; 1 0 0; 4 0 0; 10 0 0], ...           % P seul
        [4 0.02 0; 4 0.08 0; 4 0.5 0; 4 2 0], ...      % PI (kp = 4)
        [4 0.08 0; 4 0.08 1; 4 0.08 5; 4 0.08 20]};    % PID (kp = 4, ki = 0.08)
noms = {'Action proportionnelle seule', 'Action integrale (kp = 4)', ...
        'Action derivee (kp = 4, ki = 0,08)'};
for j = 1:3
    figure(2 + j); hold on
    fprintf('\n%s\n   kp     ki     kd   | erreur (m) | tr (s) | ts2%% (s) | t5%% (s) | D (%%) | Qe max\n', noms{j});
    for r = 1:size(jeux{j}, 1)
        g = jeux{j}(r, :);
        C = pid(g(1), g(2), g(3), 1/Nf);
        F = feedback(C*G, 1);
        step(cons*F, 40);
        i2 = stepinfo(cons*F);
        i5 = stepinfo(cons*F, 'SettlingTimeThreshold', 0.05);
        u  = step(cons*feedback(C, G), linspace(0, 40, 4001));
        fprintf('%5.2f %6.3f %5.1f  |   %.4f   | %6.3f |  %6.3f  |  %6.3f | %5.2f | %6.1f\n', ...
                g, cons*(1 - dcgain(F)), i2.RiseTime, i2.SettlingTime, i5.SettlingTime, ...
                i2.Overshoot, max(abs(u)));
    end
    hold off; grid on; title(noms{j})
end

%% III-4 Erreur statique, temps de reponse et depassement avant et apres PID (stepinfo)
F0 = feedback(G, 1);                       % sans PID
C  = pid(4, 0.08, 0, 1/Nf);                % reglage retenu : PI avec compensation du pole
F1 = feedback(C*G, 1);
avant = stepinfo(cons*F0), erreur_avant = cons*(1 - dcgain(F0))
apres = stepinfo(cons*F1), erreur_apres = cons*(1 - dcgain(F1))
pole_BF = pole(minreal(F1))                % -1 : boucle fermee du premier ordre, tau = 1 s

%% IV-1 MCC : modele et boucle de vitesse sans et avec PID
L = 0.011; R = 0.8; J = 0.2; f = 1e-2; kem = 1.91; kc = 1.91;
Gm  = tf(kc, conv([L R], [J f]) + [0 0 kc*kem]);        % L = 0.011 H (tableau 2.1)
Lm  = 0.011e-3;                                          % L = 0.011 mH (tableau 4.1)
Gmh = tf(kc, conv([Lm R], [J f]) + [0 0 kc*kem]);
poles_L_H  = pole(Gm)
poles_L_mH = pole(Gmh)                                   % -22.9 et -72 700 rad/s
Wref = 10;
mdl = 'TP4_IV_MCC_PID';
load_system(fullfile(dossier, [mdl '.slx']));            % PreLoadFcn : kp = 2, ki = 60, kd = 0.02
in0 = Simulink.SimulationInput(mdl);
in0 = in0.setVariable('kp', 1); in0 = in0.setVariable('ki', 0); in0 = in0.setVariable('kd', 0);
out0 = sim(in0);
out1 = sim(mdl);
figure(6)
subplot(1,2,1)
plot(out0.vitesse.Time, out0.vitesse.Data(:,1), 'r--', ...
     out1.vitesse.Time, out1.vitesse.Data(:,1), 'b'); grid on; xlim([0 0.4])
yline(Wref, 'k:'); xlabel('t (s)'); ylabel('\Omega (rad/s)')
legend('sans PID', 'avec PID (2 ; 60 ; 0,02)', 'Location', 'southeast'); title('Vitesse')
subplot(1,2,2)
plot(out1.tension.Time, out1.tension.Data, 'b'); grid on; xlim([0 0.4])
xlabel('t (s)'); ylabel('U (V)'); title('Tension de commande')

%% IV-2 et IV-3 Variation des gains kp, ki, kd
jeux = {[1 0 0; 2 0 0; 5 0 0; 10 0 0], ...
        [2 20 0; 2 45 0; 2 100 0; 2 200 0], ...
        [2 60 0; 2 60 0.01; 2 60 0.02; 2 60 0.05]};
noms = {'MCC : action proportionnelle seule', 'MCC : action integrale (kp = 2)', ...
        'MCC : action derivee (kp = 2, ki = 60)'};
for j = 1:3
    figure(6 + j); hold on
    fprintf('\n%s\n   kp     ki     kd   | erreur (rad/s) | tr (s) | ts2%% (s) | D (%%) | U max (V)\n', noms{j});
    for r = 1:size(jeux{j}, 1)
        g = jeux{j}(r, :);
        C = pid(g(1), g(2), g(3), 1/Nf);
        F = feedback(C*Gm, 1);
        step(Wref*F, 0.6);
        i2 = stepinfo(Wref*F);
        u  = step(Wref*feedback(C, Gm), linspace(0, 2, 20001));
        fprintf('%5.1f %6.1f %5.2f  |     %.4f     | %6.4f |  %6.4f  | %5.2f | %6.1f\n', ...
                g, Wref*(1 - dcgain(F)), i2.RiseTime, i2.SettlingTime, i2.Overshoot, max(abs(u)));
    end
    hold off; grid on; title(noms{j})
end

%% IV-4 Erreur statique, temps de reponse et depassement avant et apres PID (stepinfo)
C  = pid(2, 60, 0.02, 1/Nf);
F0 = feedback(Gm, 1);
F1 = feedback(C*Gm, 1);
F2 = feedback(C*Gmh, 1);                  % meme PID avec L = 0.011 mH
avant = stepinfo(Wref*F0), erreur_avant = Wref*(1 - dcgain(F0))
apres = stepinfo(Wref*F1), erreur_apres = Wref*(1 - dcgain(F1))
apres_L_mH = stepinfo(Wref*F2)

%% Complement - rejet d'un couple resistant Cr = 10 N.m a t = 0.4 s (Simulink)
in1 = Simulink.SimulationInput(mdl);
in1 = in1.setVariable('Cr', 10);
in0 = in0.setVariable('Cr', 10);
o1 = sim(in1);  o0 = sim(in0);
w1 = o1.vitesse;  w0 = o0.vitesse;
figure(10)
plot(w0.Time, w0.Data(:,1), 'r--', w1.Time, w1.Data(:,1), 'b'); grid on
xline(0.4, 'k:'); yline(Wref, 'k:'); xlabel('t (s)'); ylabel('\Omega (rad/s)')
legend('sans PID', 'avec PID', 'Location', 'east'); title('Rejet d''un couple resistant')
