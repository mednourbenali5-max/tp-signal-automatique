%% TP 2 : Convolution des signaux numeriques
% Traitement du signal - compte rendu TP2 (voir pages/ts-tp2.html)
% Objectif : convolution lineaire et circulaire, methode directe (fliplr)
% puis par FFT, longueur des resultats, comparaison au calcul analytique.
% Les fonctions sont definies a la fin du fichier (MATLAB R2016b ou plus recent).
clear all; close all; clc;

%% A - Q2 : convolution lineaire de x(n) et g(n) avec la routine conv_lin
N = 10;  M = 2*N;
x = ones(1, N);                      % x(n), n = 0..N-1
g = 0.7.^(0:M-1);                    % g(n), n = 0..M-1
y = conv_lin(x, g);                  % methode directe (fliplr)
L = N + M - 1;
fprintf('A : ecart avec la fonction conv de MATLAB = %.2e
', max(abs(y - conv(x, g))));
disp([(0:L-1)' y'])

figure(1)
subplot(3,1,1); stem(0:N-1, x, 'filled'); axis([-1 L 0 1.2]); grid on; title('x(n)')
subplot(3,1,2); stem(0:M-1, g, 'filled'); axis([-1 L 0 1.2]); grid on; title('g(n)')
subplot(3,1,3); stem(0:L-1, y, 'filled'); xlim([-1 L]); grid on
title('y(n) = x(n) * g(n)'); xlabel('n')

% Illustration : retournement puis decalage de g
x1 = [zeros(1,M-1) x zeros(1,M-1)];
m  = (0:length(x1)-1) - (M-1);       % axe des indices m
gg = fliplr(g);
decalages = [0 5 14 24];
figure(2)
for i = 1:4
    n = decalages(i);
    h = [zeros(1,n) gg zeros(1,L-1-n)];      % g(n-m)
    subplot(4,1,i)
    stem(m, x1, 'k*'); hold on
    stem(m, h, 'ro'); hold off; grid on
    axis([-M+1 N+M-2 0 1.2]); xlabel('m'); legend('x(m)', 'g(n-m)')
    title(sprintf('n = %d : y(n) = %.4f', n, sum(x1.*h)))
end

%% A - Q3 : longueur du resultat
fprintf('A : longueur de y = %d, M+N-1 = %d
', length(y), L);

%% A - Q4 : convolution lineaire par FFT
yfft = conv_lin_fft(x, g);
fprintf('A : ecart direct/FFT = %.2e
', max(abs(y - yfft)));
figure(3)
stem(0:L-1, y, 'bo-'); hold on
stem(0:L-1, yfft, 'rs:'); hold off; grid on
xlabel('n'); ylabel('y(n)'); legend('Directe', 'FFT')
title('Convolution lineaire : comparaison des deux methodes')

%% A - Q5 : verification numerique du calcul analytique de f(n) * h(n)
N = 3;  M = 2*N;
f = exp( 0.1*(0:N-1));               % f(n), n = 0..N-1
h = exp(-0.1*(0:M-1));               % h(n), n = 0..M-1
L = N + M - 1;
ya = zeros(1, L);                    % formule analytique
for n = 0:L-1
    k = max(0, n-M+1):min(N-1, n);
    ya(n+1) = exp(-0.1*n) * sum(exp(0.2*k));
end
disp([(0:L-1)' ya'])

%% A - Q6 : partie A appliquee a f(n) et h(n)
y    = conv_lin(f, h);
yfft = conv_lin_fft(f, h);
fprintf('f*h : longueur = %d, M+N-1 = %d
', length(y), L);
disp([(0:L-1)' ya' y' yfft'])
figure(4)
subplot(3,1,1); stem(0:N-1, f, 'filled'); axis([-1 L 0 1.4]); grid on; title('f(n)')
subplot(3,1,2); stem(0:M-1, h, 'filled'); axis([-1 L 0 1.4]); grid on; title('h(n)')
subplot(3,1,3); stem(0:L-1, y, 'bo-'); hold on
stem(0:L-1, yfft, 'rs:'); hold off; grid on; xlim([-1 L])
legend('Directe', 'FFT'); title('y(n) = f(n) * h(n)'); xlabel('n')

%% B - Q1 : convolution circulaire directe de x(n) et g(n), M = N = 10
N  = 10;
x  = ones(1, N);
g  = 0.7.^(0:N-1);
yc = conv_circ(x, g);
disp([(0:N-1)' yc'])

%% B - Q2 : convolution circulaire par FFT
ycfft = conv_circ_fft(x, g);
yl    = conv_lin(x, g);
yrep  = yl(1:N) + [yl(N+1:end) 0];   % repliement de la convolution lineaire
fprintf('B : ecart direct/FFT = %.2e, ecart direct/repliement = %.2e
', ...
        max(abs(yc - ycfft)), max(abs(yc - yrep)));
figure(5)
subplot(3,1,1); stem(0:2*N-2, yl, 'filled'); grid on; xlim([-1 2*N-1])
title('Convolution lineaire (longueur 2N-1 = 19)')
subplot(3,1,2); stem(0:N-1, yc, 'ko-'); grid on; axis([-1 2*N-1 0 4])
title('Convolution circulaire, methode directe (longueur N = 10)')
subplot(3,1,3); stem(0:N-1, ycfft, 'rs:'); grid on; axis([-1 2*N-1 0 4])
title('Convolution circulaire par FFT'); xlabel('n')

%% B - Q3 : longueur du resultat
fprintf('B : longueur de yc = %d, N = %d
', length(yc), N);
disp([(0:N-1)' yl(1:N)' [yl(N+1:end) 0]' yc'])   % y_l(m), y_l(m+N), y_c(m)

%% B - Q4 : verification numerique du calcul analytique (N = 3)
N = 3;
f = exp( 0.1*(0:N-1));
h = exp(-0.1*(0:N-1));
a  = 1 + exp(0.1) + exp(-0.1);
b  = 1 + exp(0.2) + exp(-0.2);
ya = [a a b]                         % resultat analytique
conv(f, h)                           % convolution lineaire, pour le repliement

%% B - Q6 : partie B appliquee a f(n) et h(n)
yc    = conv_circ(f, h);
ycfft = conv_circ_fft(f, h);
fprintf('f (circ) h : longueur = %d, N = %d
', length(yc), N);
disp([(0:N-1)' ya' yc' ycfft'])
figure(6)
subplot(3,1,1); stem(0:N-1, f, 'filled'); axis([-0.5 2.5 0 1.5]); grid on; title('f(n)')
subplot(3,1,2); stem(0:N-1, h, 'filled'); axis([-0.5 2.5 0 1.5]); grid on; title('h(n)')
subplot(3,1,3); stem(0:N-1, yc, 'bo-'); hold on
stem(0:N-1, ycfft, 'rs:'); hold off; grid on; axis([-0.5 2.5 0 4])
legend('Directe', 'FFT'); title('Convolution circulaire de f et h'); xlabel('n')

%% Annexe - verification des programmes 01 et 02 du fascicule
% Programme 01 : n = 0:20 donne 21 echantillons de g (M = 21 au lieu de 2N = 20)
% et la boucle k = 0:rg+rx-1 calcule rg+rx valeurs, dont une derniere nulle.
gP = 0.7.^(0:20);  xP = ones(1, 10);
rg = length(gP);  rx = length(xP);
g1 = [fliplr(gP) zeros(1, rx)];  x1 = [zeros(1, rg) xP];
yP = zeros(1, rg + rx);
for k = 0:rg+rx-1
    hP = [zeros(1, k+1) g1(1:end-k-1)];
    yP(k+1) = sum(hP.*x1);
end
fprintf('Programme 01 : longueur %d (M+N-1 = %d), derniere valeur %g, ecart %.1e\n', ...
        length(yP), rg+rx-1, yP(end), max(abs(yP(1:end-1) - conv(xP, gP))));
% Programme 02 : l'iteration k = 0 est ecrasee par k = 1 ; le resultat final est juste.
gg = fliplr(0.7.^(0:9));  yQ = zeros(1, 10);
for k = 0:10
    if k == 0
        yQ(k+1) = sum(ones(1,10).*gg);
    else
        hQ = [gg(end-(k-1):end) gg(1:end-k)];
        yQ(k) = sum(ones(1,10).*hQ);
    end
end
fprintf('Programme 02 : ecart avec conv_circ = %.1e\n', ...
        max(abs(yQ - conv_circ(ones(1,10), 0.7.^(0:9)))));

%% ---------------- Fonctions ----------------
function y = conv_lin(x, g)
% Convolution lineaire par retournement (fliplr), decalage, produit et somme
    N  = length(x);  M = length(g);
    L  = N + M - 1;
    x1 = [zeros(1,M-1) x zeros(1,M-1)];
    gg = fliplr(g);                          % retournement temporel
    y  = zeros(1, L);
    for n = 0:L-1
        h = [zeros(1,n) gg zeros(1,L-1-n)];  % g(n-m)
        y(n+1) = sum(x1.*h);
    end
end

function y = conv_lin_fft(x, g)
% Convolution lineaire par FFT : completer par des zeros jusqu'a N+M-1
    x1 = [x zeros(1, length(g)-1)];
    g1 = [g zeros(1, length(x)-1)];
    y  = real(ifft(fft(x1).*fft(g1)));
end

function y = conv_circ(x, g)
% Convolution circulaire (x et g de meme longueur N)
    N  = length(x);
    gr = [g(1) fliplr(g(2:end))];            % g(<-n>_N)
    y  = zeros(1, N);
    for m = 0:N-1
        h = circshift(gr, [0 m]);            % g(<m-n>_N)
        y(m+1) = sum(x.*h);
    end
end

function y = conv_circ_fft(x, g)
% Convolution circulaire par FFT : aucun ajout de zeros
    y = real(ifft(fft(x).*fft(g)));
end
