package tn.isimm.matchmycv.ai;

/**
 * FastAPI a refuse l'entree, pour une raison que le candidat doit lire.
 *
 * <p>Les deux cas prevus : un PDF dont le texte fait moins de 200 caracteres
 * (section 6.1, « document probablement scanne ou inexploitable ») et une offre
 * de moins de 3 competences extraites (section 7.6). Le message vient du
 * moteur, il n'est pas reecrit ici : le reformuler ferait deux textes a
 * maintenir, et c'est le moteur qui sait pourquoi il a refuse.
 */
public class AiRefus extends RuntimeException {

    public AiRefus(String message) {
        super(message);
    }
}
