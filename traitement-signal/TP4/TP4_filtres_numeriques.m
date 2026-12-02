%% TP 4 : Analyse des filtres numeriques
% Traitement du signal - compte rendu TP4 (voir pages/ts-tp4.html)
% Objectif : fonctions MATLAB de la transformee en Z (tf, roots, zplane, impz,
% freqz, invfreqz), puis analyse d'un filtre RII passe-bas du second ordre.
% Toolbox : Signal Processing ; Control System (pour la fonction tf).
% Convention : impz, freqz et zplane lisent les vecteurs selon les puissances
% de z^-1 ; le numerateur est complete par un zero en tete (meme longueur que
% le denominateur) pour representer exactement H(z) ecrite en puissances de z.
clear all; close all; clc;

%% I-1 Declaration de Te et des coefficients des deux fonctions de transfert
Te   = 0.01;
% Exemple 1 : H1(z) = (z - 0.3)/(z^2 - 1.3z + 0.7)
Num1 = [0 1 -0.3];           % meme longueur que Den1
Den1 = [1 -1.3 0.7];
% Exemple 2 : H2(z) = (z^2 - 0.3)/(z^3 - 1.3z^2 + 0.7z + 1.5)
Num2 = [0 1 0 -0.3];
Den2 = [1 -1.3 0.7 1.5];

%% I-2 Expression des fonctions de transfert en z (tf)
H1 = tf(Num1, Den1, Te)      % sans point-virgule : affichage
pause(5)
H2 = tf(Num2, Den2, Te)
pause(5)

%% I-3 Zeros et poles dans le plan complexe (roots, zplane)
zeros_H1 = roots(Num1)
poles_H1 = roots(Den1)
modules_H1 = abs(poles_H1)
figure(1); zplane(Num1, Den1); title('H_1(z) : zeros et poles')
pause(5)
zeros_H2 = roots(Num2)
poles_H2 = roots(Den2)
modules_H2 = abs(poles_H2)
figure(2); zplane(Num2, Den2); title('H_2(z) : zeros et poles')
pause(5)

%% I-4 Transformee en Z inverse (impz) et forme de la reponse (stem)
[h1, t1] = impz(Num1, Den1, 50, 1/Te);
disp(h1(1:8)')
figure(3); stem(t1, h1, 'filled'); grid on
xlabel('t (s)'); ylabel('h_1[n]'); title('Reponse impulsionnelle de H_1')
pause(5)
[h2, t2] = impz(Num2, Den2, 30, 1/Te);
disp(h2(1:8)')
figure(4); stem(t2, h2, 'filled'); grid on
xlabel('t (s)'); ylabel('h_2[n]'); title('Reponse impulsionnelle de H_2')
pause(5)

%% I-5 Reponse en frequence (freqz) : amplitude et phase dans la meme figure
% Remarque : dans le fascicule, freqz(Num,Den,1/Te) passe 1/Te = 100 comme
% NOMBRE DE POINTS ; la frequence d'echantillonnage est le 4e argument.
[G1, f] = freqz(Num1, Den1, 512, 1/Te);
figure(5)
subplot(2,1,1); plot(f, abs(G1)); grid on
xlabel('f (Hz)'); ylabel('|H_1|'); title('Reponse en amplitude')
subplot(2,1,2); plot(f, angle(G1)); grid on
xlabel('f (Hz)'); ylabel('Phase (rad)'); title('Reponse en phase')
[Gmax, im] = max(abs(G1));
fprintf('H1 : gain maximal %.3f a %.2f Hz, gain statique %.3f
', Gmax, f(im), sum(Num1)/sum(Den1));
pause(5)
[G2, f] = freqz(Num2, Den2, 512, 1/Te);
figure(6)
subplot(2,1,1); plot(f, abs(G2)); grid on
xlabel('f (Hz)'); ylabel('|H_2|'); title('H_2(e^{j\omega}) : module')
subplot(2,1,2); plot(f, angle(G2)); grid on
xlabel('f (Hz)'); ylabel('Phase (rad)'); title('H_2(e^{j\omega}) : phase')
pause(5)
% Complement : retrouver les coefficients de H1 avec invfreqz
[Gw, w] = freqz(Num1, Den1, 256);
[num_est, den_est] = invfreqz(Gw, w, 2, 2)

%% II-1 Filtre RII passe-bas : reponse impulsionnelle
b = [0.079 2*0.079 0.079];   % numerateur
a = [1 -1.2 0.516];          % denominateur (filtre stable)
N = 32;
n = 0:N-1;
h = impz(b, a, N);
figure(7); stem(n, h, 'filled'); grid on
xlabel('n'); ylabel('h[n]'); title('Reponse impulsionnelle du filtre RII')

%% II-2 Reponse en frequence sur L = 256 points
L = 256;
[H, w] = freqz(b, a, L);     % w en rad/echantillon, de 0 a pi
Mod_H = abs(H);
Pha_H = angle(H);
figure(8); plot(w(1:L-1), 20*log10(Mod_H(1:L-1))); grid on
xlabel('\omega (rad/echantillon)'); ylabel('Gain (dB)')
title('Reponse en amplitude (echelle logarithmique)')
figure(9); plot(w(1:L-1), Pha_H(1:L-1)); grid on
xlabel('\omega (rad/echantillon)'); ylabel('Phase (rad)')
title('Reponse en phase')

H0 = sum(b)/sum(a);                          % gain statique
k  = find(Mod_H <= H0/sqrt(2), 1);
fprintf('Gain statique = %.4f, coupure a -3 dB : %.3f rad/ech\n', H0, w(k));
wf = linspace(0, pi, 200001);                % grille fine pour la coupure exacte
Hf = freqz(b, a, wf);
fprintf('Coupure exacte : %.4f rad/ech (%.4f pi)\n', ...
        wf(find(abs(Hf) <= H0/sqrt(2), 1)), wf(find(abs(Hf) <= H0/sqrt(2), 1))/pi);

%% II-3 Poles et zeros
figure(10); zplane(b, a); title('Filtre RII : zeros et poles')
zeros_II = roots(b)
poles_II = roots(a)
modules_II = abs(poles_II)

%% II-4 Complement : denominateur pris a la lettre (instable)
a_lit = [0.516 -1.2 1];                      % 0.516z^2 - 1.2z + 1 tel qu'ecrit
modules_enonce = abs(roots(a_lit))
h_lit = impz(b, a_lit, N);                   % impz normalise par a_lit(1)
figure(11); stem(n, h_lit, 'filled'); grid on
xlabel('n'); ylabel('h[n]')
title('Denominateur 0.516z^2 - 1.2z + 1 : reponse divergente')
fprintf('h[31] = %.1f\n', h_lit(end));
