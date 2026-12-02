function terminer_modele(mdl, outdir)
%TERMINER_MODELE  Range les blocs, enregistre MDL.slx dans OUTDIR et ferme le modele.
try
    Simulink.BlockDiagram.arrangeSystem(mdl);   % disposition automatique (R2018b+)
catch
    % versions anterieures : on conserve les positions definies a la creation
end
save_system(mdl, fullfile(outdir, [mdl '.slx']));
close_system(mdl, 0);
fprintf('Modele cree : %s\n', fullfile(outdir, [mdl '.slx']));
end
