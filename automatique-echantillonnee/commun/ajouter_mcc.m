function ajouter_mcc(sys, nom, pos)
%AJOUTER_MCC  Ajoute dans SYS un sous-systeme NOM modelisant le moteur a courant continu.
%   Entree 1 : tension d'induit U (V).
%   Sortie 1 : vitesse Omega (rad/s) ; sortie 2 : courant d'induit i (A).
%   Equations du fascicule (TP2, partie IV) :
%       I(s)     = (U(s) - kem*Omega(s)) / (L*s + R)        (1)
%       Omega(s) = (kc*I(s) - Cr(s))     / (J*s + f)        (2)
%   Le couple resistant Cr est un echelon interne (amplitude Cr, instant tCr).
%   Parametres lus dans l'espace de travail : L, R, J, f, kem, kc, Cr, tCr.
b = [sys '/' nom];
add_block('built-in/Subsystem', b, 'Position', pos);
add_block('simulink/Sources/In1', [b '/U'], 'Position', [20 93 50 107]);
add_block('simulink/Math Operations/Sum', [b '/Sum1'], ...
    'IconShape', 'round', 'Inputs', '|+-', 'Position', [90 90 110 110]);
add_block('simulink/Continuous/Transfer Fcn', [b '/Electrique'], ...
    'Numerator', '1', 'Denominator', '[L R]', 'Position', [150 80 230 120]);
add_block('simulink/Math Operations/Gain', [b '/kc'], ...
    'Gain', 'kc', 'Position', [270 85 310 115]);
add_block('simulink/Math Operations/Sum', [b '/Sum2'], ...
    'IconShape', 'round', 'Inputs', '|+-', 'Position', [350 90 370 110]);
add_block('simulink/Sources/Step', [b '/Cr'], ...
    'Time', 'tCr', 'Before', '0', 'After', 'Cr', 'Position', [300 160 330 190]);
add_block('simulink/Continuous/Transfer Fcn', [b '/Mecanique'], ...
    'Numerator', '1', 'Denominator', '[J f]', 'Position', [410 80 490 120]);
add_block('simulink/Math Operations/Gain', [b '/kem'], ...
    'Gain', 'kem', 'Orientation', 'left', 'Position', [270 220 310 250]);
add_block('simulink/Sinks/Out1', [b '/Omega'], 'Position', [560 93 590 107]);
add_block('simulink/Sinks/Out1', [b '/i'], 'Position', [300 30 330 44]);
add_line(b, 'U/1', 'Sum1/1', 'autorouting', 'on');
add_line(b, 'Sum1/1', 'Electrique/1', 'autorouting', 'on');
add_line(b, 'Electrique/1', 'kc/1', 'autorouting', 'on');
add_line(b, 'Electrique/1', 'i/1', 'autorouting', 'on');
add_line(b, 'kc/1', 'Sum2/1', 'autorouting', 'on');
add_line(b, 'Cr/1', 'Sum2/2', 'autorouting', 'on');
add_line(b, 'Sum2/1', 'Mecanique/1', 'autorouting', 'on');
add_line(b, 'Mecanique/1', 'Omega/1', 'autorouting', 'on');
add_line(b, 'Mecanique/1', 'kem/1', 'autorouting', 'on');
add_line(b, 'kem/1', 'Sum1/2', 'autorouting', 'on');
end
