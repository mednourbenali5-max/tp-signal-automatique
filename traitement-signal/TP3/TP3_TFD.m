%% TP 3 : Transformee de Fourier Discrete
% Traitement du signal - compte rendu TP3 (voir pages/ts-tp3.html)
% Objectif : influence de la frequence d'echantillonnage et de la duree
% d'observation sur le spectre (normalisation, composante continue, retard,
% fuite spectrale, ajout de zeros).
% Les fonctions sont definies a la fin du fichier (MATLAB R2016b ou plus recent).
clear all; close all; clc;
Fe = 1000;  Te = 1/Fe;

%% Q1 - Generation de x1[n]
tmax = 0.1;
N  = round(tmax*Fe);                 % N = 100 echantillons
n  = 0:N-1;
x1 = 3*cos(2*pi*100*n*Te);

figure(1)
stem(n*Te, x1, 'filled'); grid on
xlabel('t = nT_e (s)'); ylabel('x_1[n]'); title('Signal x_1[n]')

%% Q2 - Parties reelle et imaginaire de X1(f)
[f, X1] = spectre(x1, Fe, N);
figure(2)
tracer_re_im(f, X1, 'X_1(f)')

%% Q3 - Spectre d'amplitude
figure(3)
stem(f, abs(X1)); grid on
xlabel('f (Hz)'); ylabel('|X_1(f)|'); title('Spectre d''amplitude de x_1[n]')

%% Q4 - Amplitudes correctes : division par N
figure(4)
stem(f, abs(X1)/N); grid on
xlabel('f (Hz)'); ylabel('|X_1(f)| / N'); title('Spectre normalise de x_1[n]')
disp('Raies de X1/N :'); afficher_raies(f, X1/N)

%% Q5 - Signal x2[n] = 5 + x1[n]
x2 = 5 + x1;
[f, X2] = spectre(x2, Fe, N);

figure(5)
stem(n*Te, x2, 'filled'); grid on
xlabel('t = nT_e (s)'); ylabel('x_2[n]'); title('Signal x_2[n]')

figure(6)
tracer_re_im(f, X2, 'X_2(f)')

figure(7)
subplot(2,1,1); stem(f, abs(X2)); grid on
xlabel('f (Hz)'); title('|X_2(f)|')
subplot(2,1,2); stem(f, abs(X2)/N); grid on
xlabel('f (Hz)'); title('|X_2(f)| / N')
disp('Raies de X2/N :'); afficher_raies(f, X2/N)

%% Q7 - Signal retarde x3[n]
x3 = 5 + cos(2*pi*100*n*Te - pi/3);
[f, X3] = spectre(x3, Fe, N);

figure(8)
tracer_re_im(f, X3/N, 'X_3(f) / N')

figure(9)
stem(f, abs(X3)/N); grid on
xlabel('f (Hz)'); title('|X_3(f)| / N')
disp('Raies de X3/N :'); afficher_raies(f, X3/N)

% Meme signal sans retard, pour isoler l'effet du retard (Q8)
[f, Xr] = spectre(5 + cos(2*pi*100*n*Te), Fe, N);
disp('Raies sans retard (amplitude 1) :'); afficher_raies(f, Xr/N)

%% Q9 - Signal a 105 Hz
x4 = 5 + cos(2*pi*105*n*Te);
[f, X4] = spectre(x4, Fe, N);
figure(10)
stem(f, abs(X4)/N); grid on; xlim([-250 250])
xlabel('f (Hz)'); title('|X_4(f)| / N, t_{max} = 0.1 s')

%% Q10 - Influence du temps d'acquisition
durees = [0.05 0.1 0.2];
figure(11)
for k = 1:3
    Nk = round(durees(k)*Fe);
    xk = 5 + cos(2*pi*105*(0:Nk-1)*Te);
    [fk, Xk] = spectre(xk, Fe, Nk);
    subplot(3,1,k)
    stem(fk, abs(Xk)/Nk); grid on; xlim([-250 250]); xlabel('f (Hz)')
    title(sprintf('t_{max} = %g s, N = %d, \\Delta f = %g Hz', ...
          durees(k), Nk, Fe/Nk))
    fprintf('tmax = %g s, raies positives superieures a 0.05 :\n', durees(k))
    i = find(fk > 0 & fk < 200 & abs(Xk)/Nk > 0.05);
    disp([fk(i)' abs(Xk(i))'/Nk])
end

%% Q11 - Indice p tel que 2^p depasse N
tmax = 0.05;
N = round(tmax*Fe);
p = indice_p(N);
fprintf('N = %d, p = %d, 2^p = %d\n', N, p, 2^p);

%% Q12 - Ajout de zeros
n  = 0:N-1;
x4 = 5 + cos(2*pi*105*n*Te);
x5 = [x4 zeros(1, 2^p - N)];
[f4, X4] = spectre(x4, Fe, N);
[f5, X5] = spectre(x5, Fe, 2^p);
[fd, Xd] = spectre(x4, Fe, 4096);    % tres grand nombre de zeros

figure(12)
subplot(3,1,1); stem(f4, abs(X4)/N); grid on; xlim([-250 250])
title('x_4[n] : N = 50 points')
subplot(3,1,2); stem(f5, abs(X5)/N); grid on; xlim([-250 250])
title('x_5[n] : 64 points (14 zeros ajoutes)')
subplot(3,1,3); plot(fd, abs(Xd)/N); hold on
stem(f5, abs(X5)/N); hold off; grid on; xlim([-250 250]); xlabel('f (Hz)')
title('64 points et courbe obtenue avec 4096 points')

%% Complement - Ajout de zeros sans la composante continue
xa = x4 - 5;                          % cosinus a 105 Hz seul
[fa, Xa] = spectre(xa, Fe, N);
[fz, Xz] = spectre(xa, Fe, 4096);
i = find(fz > 0);
[Am, im] = max(abs(Xz(i))/N);
fprintf('Sans composante continue : maximum %.3f a %.2f Hz\n', Am, fz(i(im)));

figure(13)
plot(fz, abs(Xz)/N); hold on
stem(fa, abs(Xa)/N); hold off; grid on; xlim([0 250]); xlabel('f (Hz)')
legend('4096 points', '50 points')
title('Cosinus a 105 Hz seul : effet de l''ajout de zeros')

%% ---------------- Fonctions ----------------
function [f, X] = spectre(x, Fe, Nfft)
% TFD sur Nfft points, centree sur f = 0
    X = fftshift(fft(x, Nfft));
    f = (-floor(Nfft/2) : ceil(Nfft/2)-1)*Fe/Nfft;
end

function tracer_re_im(f, X, nom)
% Parties reelle et imaginaire sur deux lignes, avec la meme echelle
    M = 1.1*max(abs(X));
    subplot(2,1,1); stem(f, real(X)); grid on; ylim([-M M])
    xlabel('f (Hz)'); title(['Partie reelle de ' nom])
    subplot(2,1,2); stem(f, imag(X)); grid on; ylim([-M M])
    xlabel('f (Hz)'); title(['Partie imaginaire de ' nom])
end

function afficher_raies(f, X)
% Affiche les raies non nulles : f, partie reelle, partie imaginaire, module
    k = find(abs(X) > 1e-6);
    k = k(:);
    disp([reshape(f(k),[],1) reshape(real(X(k)),[],1) ...
          reshape(imag(X(k)),[],1) reshape(abs(X(k)),[],1)])
end

function p = indice_p(N)
% Plus petit p tel que 2^p depasse strictement N
    p = 0;
    while 2^p <= N
        p = p + 1;
    end
end
