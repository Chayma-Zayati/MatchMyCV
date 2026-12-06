package tn.isimm.matchmycv.ai;

/**
 * FastAPI n'a pas repondu, ou a repondu autre chose qu'un resultat exploitable.
 *
 * <p>Distincte d'un refus metier : une offre trop pauvre ou un PDF inexploitable
 * sont des 422 que FastAPI explique, et que {@link AiRefus} porte. Celle-ci dit
 * que le service d'IA est en panne ou injoignable.
 */
public class AiIndisponible extends RuntimeException {

    public AiIndisponible(String message, Throwable cause) {
        super(message, cause);
    }

    public AiIndisponible(String message) {
        super(message);
    }
}
