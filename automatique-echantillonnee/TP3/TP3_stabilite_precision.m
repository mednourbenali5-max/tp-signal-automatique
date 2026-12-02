%% TP3 : Stabilite et precision d'un systeme echantillonne asservi
% Automatique echantillonnee - compte rendu TP3 (voir pages/ae-tp3.html)
% Objectif : effet de la periode d'echantillonnage T et du correcteur
% proportionnel numerique C = K sur la stabilite et la precision.
% Toolbox : Control System, Simulink.
clear; close all; clc;
dossier = fileparts(which('TP3_stabilite_precision.m'));
if isempty(dossier), dossier = pwd; end
addpath(dossier, fullfile(dossier, '..', 'commun'));
if ~exist(fullfile(dossier, 'TP3_III_reservoir.slx'), 'file')
    generate_slx_TP3(dossier);
end

%% II-3 Fonction de transfert en z en boucle fermee (calcul analytique)
% G(z) = (1 - z^-1) Z{G1(s)/s} = (1 - a)/(z - a), avec a = e^{-T}
% F(z) = K G(z)/(1 + K G(z)) = K(1 - a)/(z - a + K(1 - a))
T = 0.5;  K = 1;
a = exp(-T);
fprintf('a = e^{-T} = %.4f ; G(z) = %.4f/(z - %.4f)\n', a, 1 - a, a);
fprintf('F(z) = %.4f/(z - %.4f) pour K = %g\n', K*(1 - a), a - K*(1 - a), K);

%% II-4 Verification par MATLAB (tf, c2d, feedback)
G1 = tf(1, [1 1])
Gz = c2d(G1, T, 'zoh')
Fz = feedback(K*Gz, 1)

%% II-5 Ordre, poles, zeros et stabilite (rlocus)
ordre   = order(Fz)
poles_F = pole(Fz)
zeros_F = zero(Fz)
Klim = (1 + a)/(1 - a)                      % pole en z = -1 (critere de Jury)
figure(1); rlocus(Gz); zgrid; axis equal
title('Lieu des racines de 1 + K G(z) = 0, T = 0,5 s')
% verification numerique : premier K pour lequel |pole| >= 1
Kv = linspace(1, 6, 50001);
Klim_num = Kv(find(abs(a - Kv*(1 - a)) >= 1, 1))

%% II-6 Reponse du systeme (Simulink)
mdl = 'TP3_II_boucle_echantillonnee';
load_system(fullfile(dossier, [mdl '.slx']));   % PreLoadFcn : K = 1, T = 0.5, cons = 1
out = sim(mdl);
s = out.sortie_tp3;
figure(2)
plot(s.Time, s.Data(:,2), 'k:', s.Time, s.Data(:,1), 'b'); grid on
xlabel('t (s)'); legend('consigne e(t)', 'sortie s(t)'); title('K = 1, T = 0,5 s')

%% II-7 Stabilite pour differentes valeurs de K et valeur limite
Kliste = [1 3 Klim 4.5];
figure(3)
for k = 1:numel(Kliste)
    in  = Simulink.SimulationInput(mdl);
    in  = in.setVariable('K', Kliste(k));
    out = sim(in);
    s   = out.sortie_tp3;
    p   = a - Kliste(k)*(1 - a);
    subplot(4,1,k)
    plot(s.Time, s.Data(:,2), 'k:', s.Time, s.Data(:,1), 'b'); hold on
    [yk, tk] = step(feedback(Kliste(k)*Gz, 1), 10);
    stem(tk, yk, 'r', 'filled', 'MarkerSize', 3); hold off; grid on
    ylim([-1.2 3]); xlabel('t (s)')
    title(sprintf('K = %.3f : pole z = %.3f, erreur statique 1/(1+K) = %.3f', ...
                  Kliste(k), p, 1/(1 + Kliste(k))))
end
% Influence de T sur la valeur limite : Klim = coth(T/2)
for Tk = [0.1 0.2 0.5 1 2]
    fprintf('T = %3.1f s : Klim = %7.3f, erreur minimale 1/(1+Klim) = %.4f\n', ...
            Tk, coth(Tk/2), 1/(1 + coth(Tk/2)));
end

%% III-1 Reservoir : fonction de transfert en z en boucle fermee
% G(z) = 12.5 (1 - b)/(z - b), b = e^{-T/50} ; F(z) = 12.5 K (1 - b)/(z - b + 12.5 K (1 - b))
G1r  = tf(12.5, [50 1]);
cons = 2;                                   % consigne de hauteur (m)
T = 5;  K = 0.5;
b = exp(-T/50);
fprintf('T = %g s : b = %.4f ; G(z) = %.4f/(z - %.4f)\n', T, b, 12.5*(1 - b), b);

%% III-2 Verification par MATLAB (tf, c2d, feedback)
Gzr = c2d(G1r, T, 'zoh')
Fzr = feedback(K*Gzr, 1)

%% III-3 Reponse pour differentes periodes d'echantillonnage (Simulink, K = 0.5)
mdl = 'TP3_III_reservoir';
load_system(fullfile(dossier, [mdl '.slx']));   % PreLoadFcn : K = 0.5, T = 5, cons = 2
Tliste = [1 5 10 25];
figure(4)
for k = 1:numel(Tliste)
    in  = Simulink.SimulationInput(mdl);
    in  = in.setVariable('T', Tliste(k));
    out = sim(in);
    h   = out.hauteur;
    bk  = exp(-Tliste(k)/50);
    pk  = bk - 12.5*K*(1 - bk);
    subplot(2,2,k)
    plot(h.Time, h.Data(:,1), 'b'); grid on; ylim([-1 5]); xlabel('t (s)'); ylabel('H (m)')
    title(sprintf('T = %g s : pole z = %.3f, Klim = %.3f', Tliste(k), pk, ...
                  (1 + bk)/(12.5*(1 - bk))))
end

%% III-4 Valeur de K pour la consigne de 2 m
% H_inf = 2 * 12.5K/(1 + 12.5K) < 2 m pour tout K fini (systeme de classe 0).
% Tolerance tol sur l'erreur statique : K >= (1/tol - 1)/12.5 ; stabilite : K < Klim(T).
for tol = [0.05 0.02 0.01]
    fprintf('Erreur <= %2.0f %% : K >= %.3f\n', 100*tol, (1/tol - 1)/12.5);
end
T  = 1;  b = exp(-T/50);
Klim_T1  = (1 + b)/(12.5*(1 - b))           % 8.000 pour T = 1 s
K_pile   = b/(12.5*(1 - b))                 % pole en z = 0 (reponse pile)
in  = Simulink.SimulationInput(mdl);
in  = in.setVariable('T', 1);
in  = in.setVariable('K', 4);
out = sim(in);
h   = out.hauteur;
fprintf('K = 4, T = 1 s : H final = %.4f m, erreur = %.4f m\n', h.Data(end,1), cons - h.Data(end,1));
figure(5)
plot(h.Time, h.Data(:,2), 'k:', h.Time, h.Data(:,1), 'b'); grid on; xlim([0 30])
xlabel('t (s)'); ylabel('H (m)'); title('T = 1 s, K = 4 : H_\infty = 1,961 m')

%% III-5 Poles, zeros et stabilite (rlocus)
Gzr1 = c2d(G1r, 1, 'zoh');
poles_F = pole(feedback(4*Gzr1, 1))
zeros_F = zero(feedback(4*Gzr1, 1))
figure(6); rlocus(Gzr1); zgrid; axis equal; title('Reservoir : lieu des racines, T = 1 s')

%% III-6 Erreur statique
for K = [0.5 1.52 4 7.92]
    fprintf('K = %5.2f : erreur statique = 2/(1 + 12.5K) = %.4f m\n', K, cons/(1 + 12.5*K));
end
