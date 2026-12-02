function preparer_modele(mdl, outdir)
%PREPARER_MODELE  Cree un modele Simulink vide nomme MDL.
%   Ferme une eventuelle version deja chargee et supprime l'ancien fichier
%   MDL.slx du dossier OUTDIR, pour une regeneration propre.
if bdIsLoaded(mdl)
    close_system(mdl, 0);
end
f = fullfile(outdir, [mdl '.slx']);
if exist(f, 'file')
    delete(f);
end
new_system(mdl);
end
