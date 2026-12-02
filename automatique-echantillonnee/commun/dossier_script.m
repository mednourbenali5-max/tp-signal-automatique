function d = dossier_script(nom)
%DOSSIER_SCRIPT  Dossier du fichier NOM (utilisable aussi en execution par sections).
d = fileparts(which(nom));
if isempty(d)
    d = pwd;
end
end
