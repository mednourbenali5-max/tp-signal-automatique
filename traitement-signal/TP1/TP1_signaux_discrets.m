%% TP 1 : Signaux discrets
% Traitement du signal - compte rendu TP1 (voir pages/ts-tp1.html)
% Objectif : generer et manipuler des signaux, etudier l'echantillonnage
% (Shannon, repliement) et le bruit de quantification.
% Toolbox : Signal Processing (freqz). Chaque section %% correspond a une
% question du fascicule ; executer section par section (Ctrl+Entree).
clear all; close all; clc;

%% 1.1 - Q1 : cosinus de periode 5
t  = 0:0.01:30;                  % temps (s)
T1 = 5;
s1 = cos(2*pi*t/T1);

figure(1)
plot(t, s1, 'b'); grid on
axis([0 30 -1.5 1.5])
xlabel('Temps t (s)'); ylabel('Amplitude')
title('Signal cosinus de periode T_1 = 5 s')

%% 1.1 - Q2 : signal carre de periode 3
T2 = 3;
u  = sin(2*pi*t/T2);
u(abs(u) < 1e-10) = 0;           % supprime les residus d'arrondi aux zeros
s2 = sign(u);

figure(2)
plot(t, s2, 'r'); grid on
axis([0 30 -1.5 1.5])
xlabel('Temps t (s)'); ylabel('Amplitude')
title('Signal carre de periode T_2 = 3 s')

%% 1.1 - Q3 : somme des deux signaux
s3 = s1 + s2;
T  = lcm(T1, T2);                % PPCM des deux periodes

for Tk = [T1 T2 T]               % test : s3(t + Tk) = s3(t) ?
    D = round(Tk/0.01);          % decalage en nombre d'echantillons
    ecart = max(abs(s3(1+D:end) - s3(1:end-D)));
    fprintf('Decalage %2d s : ecart maximal = %.3g\n', Tk, ecart);
end

figure(3)
plot(t, s3, 'm'); grid on
axis([0 30 -2.5 2.5])
xlabel('Temps t (s)'); ylabel('Amplitude')
title('Somme s_1(t) + s_2(t), periode T = 15 s')

%% 1.1 - Q4 : les trois courbes dans la meme fenetre
figure(4)
subplot(3,1,1); plot(t, s1, 'b'); grid on; axis([0 30 -1.5 1.5])
xlabel('t (s)'); ylabel('Amplitude'); title('Cosinus, T_1 = 5 s')
subplot(3,1,2); plot(t, s2, 'r'); grid on; axis([0 30 -1.5 1.5])
xlabel('t (s)'); ylabel('Amplitude'); title('Signal carre, T_2 = 3 s')
subplot(3,1,3); plot(t, s3, 'm'); grid on; axis([0 30 -2.5 2.5])
xlabel('t (s)'); ylabel('Amplitude'); title('Somme, T = 15 s')

%% 1.2 - Q1 : signal x(t) de periode 1 ms
f0   = 1000;                     % T0 = 1 ms
tmax = 20e-3;
dt   = 20e-6;
t    = 0:dt:tmax;
x    = sin(2*pi*f0*t);

figure(5)
subplot(5,1,1)
plot(t*1000, x); grid on; axis([0 20 -1.2 1.2])
xlabel('t (ms)'); title('x(t), f_0 = 1 kHz')

%% 1.2 - Q2 : echantillonnage a 4, 2, 1.1 et 0.9 kHz
Fe = [4000 2000 1100 900];       % frequences d'echantillonnage (Hz)
figure(5)
for k = 1:4
    n  = 0:floor(tmax*Fe(k) + 1e-9);
    xn = sin(2*pi*f0*n/Fe(k));
    fprintf('Fe = %4d Hz : %d echantillons sur 20 ms
', Fe(k), length(n));
    subplot(5,1,k+1)
    stem(n/Fe(k)*1000, xn, 'filled', 'MarkerSize', 3); grid on
    axis([0 20 -1.2 1.2])
    xlabel('t = nT_e (ms)')
    title(sprintf('x[n], F_e = %g kHz', Fe(k)/1000))
end

% Zoom sur 10 ms : signal d'origine et signal apparent
fa = abs(f0 - Fe.*round(f0./Fe));    % frequence apparente (Hz)
figure(6)
for k = 1:4
    n  = 0:floor(10e-3*Fe(k) + 1e-9);
    xn = sin(2*pi*f0*n/Fe(k));
    subplot(4,1,k)
    plot(t*1000, x, ':'); hold on
    stem(n/Fe(k)*1000, xn, 'r', 'filled', 'MarkerSize', 3)
    if Fe(k) < 2*f0                  % repliement
        signe = sign(f0 - Fe(k)*round(f0/Fe(k)));
        plot(t*1000, signe*sin(2*pi*fa(k)*t), 'k--')
    end
    hold off; grid on; axis([0 10 -1.2 1.2])
    xlabel('t (ms)')
    title(sprintf('F_e = %g kHz', Fe(k)/1000))
end

%% 1.2 - Q3 : spectres avec freqz
Nf = 4096;
figure(7)
[H, f] = freqz(x, 1, Nf, 1/dt);
subplot(5,1,1)
plot(f, 2*abs(H)/length(x)); grid on; axis([0 2000 0 1.2])
xlabel('f (Hz)'); title('Spectre de x(t) (pas de 20 us, soit 50 kHz)')
for k = 1:4
    n  = 0:floor(tmax*Fe(k) + 1e-9);
    xn = sin(2*pi*f0*n/Fe(k));
    [H, f] = freqz(xn, 1, Nf, Fe(k));
    S = 2*abs(H)/length(xn);         % amplitude normalisee
    [Smax, im] = max(S);
    fprintf('Fe = %4d Hz : maximum %.3g a %.1f Hz\n', Fe(k), Smax, f(im));
    subplot(5,1,k+1)
    plot(f, S); grid on; axis([0 2000 0 1.2])
    xlabel('f (Hz)')
    title(sprintf('Spectre de x[n], F_e = %g kHz', Fe(k)/1000))
end

%% 1.3 - Q1 : signal x(t) (meme signal qu'en 1.2)
f0 = 1000; tmax = 20e-3; dt = 20e-6;
t  = 0:dt:tmax;
x  = sin(2*pi*f0*t);             % 1001 points, pas de 20 us

%% 1.3 - Q2 : frequence de Nyquist
fc = 2*f0;                       % cadence minimale de Shannon : 2 kHz
fprintf('fc = %g Hz
', fc);

%% 1.3 - Q3 : echantillonnage a 2 fc
Fq = 2*fc;                       % frequence d'echantillonnage : 4 kHz
n  = 0:floor(tmax*Fq + 1e-9);
xn = sin(2*pi*f0*n/Fq);          % 81 echantillons : 0, 1, 0, -1, ...
fprintf('%d echantillons, Ps = %.4f
', length(xn), mean(xn.^2));

%% 1.3 - Q4 : quantification lineaire a N = 64 et 256 niveaux
A   = 1;                         % plage du quantificateur : [-A, A]
num = 8;
for N = [64 256]
    q = 2*A/N;                   % pas de quantification
    % quantificateur uniforme a milieu de marche, N niveaux
    quantif = @(v) (min(max(floor(v/q), -N/2), N/2-1) + 0.5)*q;
    xq = quantif(xn);
    e  = xn - xq;
    fprintf('N = %3d : pas q = %.7f, |e| max = %.7f (q/2 = %.7f)
', N, q, max(abs(e)), q/2);

    figure(num)
    subplot(2,1,1)
    stem(n/Fq*1000, xn, 'b'); hold on
    stem(n/Fq*1000, xq, 'r--x'); hold off; grid on
    axis([0 5 -1.2 1.2]); xlabel('t (ms)'); legend('x[n]', 'x_q[n]')
    title(sprintf('Echantillons et valeurs quantifiees, N = %d', N))
    subplot(2,1,2)
    stem(n/Fq*1000, e, 'k'); grid on
    axis([0 5 -1.5*q/2 1.5*q/2]); xlabel('t (ms)')
    title('Erreur de quantification e[n] = x[n] - x_q[n]')
    num = num + 1;
end

%% 1.3 - Q5 : rapport signal sur bruit de quantification
xd = sin(2*pi*f0*(0:1e-7:tmax)); % version tres dense, pour comparaison
for N = [64 256]
    q = 2*A/N;
    quantif = @(v) (min(max(floor(v/q), -N/2), N/2-1) + 0.5)*q;
    e     = xn - quantif(xn);
    SNRp  = 10*log10(sum(xn.^2)/sum(e.^2));          % mesure a 4 kHz
    e50   = x - quantif(x);
    SNR50 = 10*log10(sum(x.^2)/sum(e50.^2));         % mesure a 50 kHz
    ed    = xd - quantif(xd);
    SNRd  = 10*log10(sum(xd.^2)/sum(ed.^2));         % mesure, signal dense
    SNRt  = 10*log10(1.5*N^2);                       % theorie : 6.02 b + 1.76
    fprintf('N = %3d : SNR 4 kHz = %.2f dB, 50 kHz = %.2f dB
', N, SNRp, SNR50);
    fprintf('          SNR dense = %.2f dB, theorie = %.2f dB
', SNRd, SNRt);
end

%% 1.3 - Complement : distribution de l'erreur (N = 64)
q  = 2/64;
quantif = @(v) (min(max(floor(v/q), -32), 31) + 0.5)*q;
e4 = xn - quantif(xn);                % 81 echantillons a 4 kHz
ed = xd - quantif(xd);                % signal tres dense
fprintf('Variance de e (dense) / q^2 = %.4f (loi uniforme : 1/12 = %.4f)\n', ...
        var(ed)/q^2, 1/12);
figure(10)
subplot(1,2,1)
histogram(e4/q, 'BinWidth', 0.05, 'Normalization', 'probability'); grid on
xlim([-0.75 0.75]); xlabel('e / \Delta'); ylabel('Proportion')
title('F_e = 4 kHz : 81 echantillons')
subplot(1,2,2)
histogram(ed/q, 40, 'BinLimits', [-0.5 0.5], 'Normalization', 'pdf'); hold on
plot([-0.5 0.5], [1 1], 'k--'); hold off; grid on
xlim([-0.75 0.75]); xlabel('e / \Delta'); ylabel('Densite')
title('Signal dense (pas de 0,1 \mus)'); legend('histogramme', 'loi uniforme')
