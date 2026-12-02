%% TP2 : Discretisation d'un signal a temps continu
% Automatique echantillonnee - compte rendu TP2 (voir pages/ae-tp2.html)
% Objectif : effet du bloqueur d'ordre zero (BOZ), discretisation de
% G(s) = 9/(s+9) (c2d avec et sans BOZ) puis du moteur a courant continu.
% Toolbox : Control System, Simulink.
clear; close all; clc;
dossier = fileparts(which('TP2_discretisation.m'));
if isempty(dossier), dossier = pwd; end
addpath(dossier, fullfile(dossier, '..', 'commun'));
if ~exist(fullfile(dossier, 'TP2_IV_MCC.slx'), 'file')
    generate_slx_TP2(dossier);
end

%% II - Effet du bloqueur d'ordre zero sur une sinusoide de 1 rad/s
mdl = 'TP2_II_BOZ_sinus';
load_system(fullfile(dossier, [mdl '.slx']));
Tliste = [0.1 0.5 2 4];
figure(1)
for k = 1:numel(Tliste)
    T   = Tliste(k);
    in  = Simulink.SimulationInput(mdl);
    in  = in.setVariable('T', T);
    out = sim(in);
    s   = out.sortie_boz;                       % colonnes : [sortie BOZ, sinusoide]
    subplot(4,1,k)
    plot(s.Time, s.Data(:,2), 'k:', s.Time, s.Data(:,1), 'b'); grid on
    axis([0 20 -1.25 1.25]); xlabel('t (s)')
    title(sprintf('T = %g s', T))
    fprintf(['T = %4.1f s : we = %6.2f rad/s, gain sin(T/2)/(T/2) = %.4f, ' ...
             'retard moyen T/2 = %.2f s (%.1f deg a 1 rad/s)\n'], ...
            T, 2*pi/T, sin(T/2)/(T/2), T/2, T/2*180/pi);
end
legend('sinusoide (1 rad/s)', 'sortie du Zero-Order Hold')
% Shannon : we = 2*pi/T > 2*1 rad/s  <=>  T < pi s. Pour T = 4 s, repliement :
fprintf('T = 4 s : pulsation apparente |1 - 2*pi/4| = %.4f rad/s\n', abs(1 - 2*pi/4));

%% III-1 Systeme continu du premier ordre (tf)
G = tf(9, [1 9])

%% III-2 Poles et zeros (rlocus)
poles_G = pole(G)              % -9
zeros_G = zero(G)              % aucun zero fini
figure(2); rlocus(G); grid on
title('Lieu des racines de 1 + K G(s) = 0, G(s) = 9/(s+9)')

%% III-3 Diagramme des poles et des zeros (bloc Zero-Pole)
Gzpk = zpk([], -9, 9)          % parametres du bloc Zero-Pole : zeros [], poles [-9], gain 9
figure(3); pzmap(Gzpk); grid on

%% III-4 Transformee en Z avec BOZ (c2d)
T  = 0.05;
Gz = c2d(G, T, 'zoh')
a  = exp(-9*T);
fprintf('Analytique : G(z) = (1 - e^{-9T})/(z - e^{-9T}) = %.4f/(z - %.4f)\n', 1 - a, a);
for Tk = [0.01 0.05 0.1 0.2]
    [nk, dk] = tfdata(c2d(G, Tk, 'zoh'), 'v');
    fprintf('T = %4.2f s : G(z) = %.4f/(z - %.4f), pole e^{-9T} = %.4f\n', ...
            Tk, nk(end), -dk(end), exp(-9*Tk));
end

%% III-5 Schema bloc Simulink : BOZ + G(s), bloc Zero-Pole, G(z)
mdl = 'TP2_III_premier_ordre_BOZ';
load_system(fullfile(dossier, [mdl '.slx']));   % PreLoadFcn : T = 0.05, numz, denz
out = sim(mdl);
s = out.sortie_c2d;                             % [BOZ + G(s), Zero-Pole, G(z)]
figure(4)
plot(s.Time, s.Data(:,2), 'k:', s.Time, s.Data(:,1), 'b', s.Time, s.Data(:,3), 'r--'); grid on
xlabel('t (s)'); legend('continu (Zero-Pole)', 'BOZ + G(s)', 'G(z)', 'Location', 'southeast')
title('Reponses indicielles, T = 0,05 s')

%% III-6 Discretisation sans BOZ : invariance impulsionnelle ('imp')
Gimp = c2d(G, T, 'impulse')    % methode 'impulse' (abregee 'imp' dans le fascicule)
gain_statique_zoh = dcgain(Gz)
gain_statique_imp = dcgain(Gimp)            % 9T/(1 - e^{-9T}) = 1.2418 pour T = 0.05 s
figure(5)
subplot(1,2,1); step(G, 'k:', Gz, 'b', Gimp, 'r', 0.8); grid on
legend('continu', 'c2d zoh', 'c2d impulse', 'Location', 'southeast')
title('Reponses indicielles')
subplot(1,2,2); impulse(G, 'k:', Gz, 'b', Gimp, 'r', 0.8); grid on
title('Reponses impulsionnelles')

%% IV-1 Moteur a courant continu : fonction de transfert Omega(s)/U(s)
L = 0.011; R = 0.8; J = 0.2; f = 1e-2; kem = 1.91; kc = 1.91; U = 200; Cr = 0; tCr = 0.2;
den = conv([L R], [J f]) + [0 0 kc*kem];       % (Ls + R)(Js + f) + kc*kem
Gm  = tf(kc, den)
damp(Gm)                                       % poles, pulsation propre, amortissement
Omega_inf = U*dcgain(Gm)                       % vitesse finale (rad/s)
tau_e = L/R, tau_em = R*J/(kc*kem)             % constantes de temps

%% IV-2 Transformee en Z du MCC
T   = 0.01;
Gmz = c2d(Gm, T, 'zoh')
poles_z = pole(Gmz)
poles_s_echantillonnes = exp(pole(Gm)*T)       % z = e^{sT}
zeros_z = zero(Gmz)
figure(6); pzmap(Gmz); zgrid; axis equal

%% IV-3 Reponse avec BOZ (Simulink) et essai en rampe
mdl = 'TP2_IV_MCC';
load_system(fullfile(dossier, [mdl '.slx']));   % PreLoadFcn : parametres du tableau 2.1
out = sim(mdl);
w = out.omega;                                  % [avec BOZ, sans BOZ]
figure(7)
subplot(1,2,1)
plot(w.Time, w.Data(:,2), 'k:', w.Time, w.Data(:,1), 'b'); hold on
[yd, td] = step(U*Gmz, 0.3);
stem(td, yd, 'b', 'filled', 'MarkerSize', 3); hold off; grid on
xlabel('t (s)'); ylabel('\Omega (rad/s)'); title('Echelon U = 200 V')
legend('sans BOZ', 'avec BOZ, T = 0,01 s', 'G(z) : echantillons', 'Location', 'southeast')
% Rampe 0 -> 200 V en 0,2 s, BOZ de periode T2 = 0,05 s (effet visible du BOZ)
T2 = 0.05;
t  = (0:1e-4:0.5)';
ur = U*min(t/0.2, 1);                           % rampe continue
uz = U*min(floor(t/T2)*T2/0.2, 1);              % meme rampe apres BOZ (escalier)
yr = lsim(Gm, ur, t);
yz = lsim(Gm, uz, t);
subplot(1,2,2)
plot(t, ur/2, 'k:', t, uz/2, 'r', t, yr, 'k--', t, yz, 'b'); grid on
xlabel('t (s)'); title('Rampe de 0 a 200 V en 0,2 s, T = 0,05 s')
legend('U(t)/2', 'U_{BOZ}(t)/2', '\Omega sans BOZ', '\Omega avec BOZ', 'Location', 'southeast')
niv = [40 60 80];                               % niveaux de vitesse compares (rad/s)
tcross = @(y, lvl) t(find(y >= lvl, 1));        % premier instant ou y atteint lvl
retard = mean(arrayfun(@(l) tcross(yz, l) - tcross(yr, l), niv));
fprintf('Retard moyen introduit par le BOZ sur la rampe : %.1f ms (T/2 = %.1f ms)\n', ...
        1e3*retard, 1e3*T2/2);

%% IV-4 Reponse en l'absence du BOZ (discretisation 'impulse')
Gmi = c2d(Gm, T, 'impulse')
fprintf('Gain statique : continu %.4f, zoh %.4f, impulse %.4f\n', ...
        dcgain(Gm), dcgain(Gmz), dcgain(Gmi));
figure(8)
step(U*Gm, 'k:', U*Gmz, 'b', U*Gmi, 'r', 0.3); grid on
legend('continu', 'c2d zoh (avec BOZ)', 'c2d impulse (sans BOZ)', 'Location', 'southeast')
title('MCC : modele avec et sans BOZ (T = 0,01 s)')
