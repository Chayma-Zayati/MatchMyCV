package tn.isimm.matchmycv.cv;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import java.io.IOException;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

/**
 * {@code POST /api/cvs} et {@code GET /api/cvs/{id}} (section 17.2).
 *
 * <p>Les controles de la section 27 sont faits <strong>ici</strong>, avant tout
 * appel au moteur : taille, signature, type declare. FastAPI les refait de son
 * cote, et c'est voulu -- aucun des deux services ne doit faire confiance a
 * l'autre sur la validite d'une entree.
 */
@RestController
@RequestMapping("/api/cvs")
@Validated
public class CvController {

    /** 5 Mo, section 27. */
    static final int TAILLE_MAX = 5 * 1024 * 1024;

    /** La signature d'un PDF. Le type declare par le client ne prouve rien. */
    private static final byte[] SIGNATURE = {'%', 'P', 'D', 'F'};

    private final CvService service;

    public CvController(CvService service) {
        this.service = service;
    }

    @PostMapping(consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<CvDtos.CvVue> televerser(
            @RequestParam("file") MultipartFile fichier,
            /**
             * Libelle ANONYME. La section 27 interdit qu'un CV porte le nom du
             * candidat ; le motif refuse donc tout ce qui n'est pas un
             * identifiant court et neutre.
             */
            @RequestParam("label")
            @NotBlank
            @Pattern(regexp = "[A-Za-z0-9_-]{1,32}",
                    message = "Le libelle doit etre un identifiant anonyme court "
                            + "(lettres, chiffres, tiret, souligne).")
            String libelle,
            @RequestParam(name = "synthetic", defaultValue = "true") boolean synthetique) {

        byte[] contenu = octets(fichier);
        if (contenu.length == 0) {
            throw refus(HttpStatus.BAD_REQUEST, "Le fichier est vide.");
        }
        if (contenu.length > TAILLE_MAX) {
            throw refus(HttpStatus.PAYLOAD_TOO_LARGE,
                    "Fichier de " + (contenu.length / 1024) + " Ko : la limite est de 5 Mo.");
        }
        if (!commenceParUnPdf(contenu)) {
            throw refus(HttpStatus.UNSUPPORTED_MEDIA_TYPE,
                    "Ce fichier ne commence pas par la signature d'un PDF. "
                            + "MatchMyCV ne lit que des PDF textuels.");
        }
        String type = fichier.getContentType();
        if (type != null && !MediaType.APPLICATION_PDF_VALUE.equals(type)) {
            throw refus(HttpStatus.UNSUPPORTED_MEDIA_TYPE,
                    "Type declare " + type + " : seul application/pdf est accepte.");
        }

        CvDtos.CvVue vue = service.enregistrer(contenu, libelle, synthetique);
        return ResponseEntity.status(HttpStatus.CREATED).body(vue);
    }

    @GetMapping("/{id}")
    public CvDtos.CvVue consulter(@PathVariable Long id) {
        return service.consulter(id);
    }

    // -------------------------------------------------------------------------

    private static boolean commenceParUnPdf(byte[] contenu) {
        if (contenu.length < SIGNATURE.length) {
            return false;
        }
        for (int i = 0; i < SIGNATURE.length; i++) {
            if (contenu[i] != SIGNATURE[i]) {
                return false;
            }
        }
        return true;
    }

    private static byte[] octets(MultipartFile fichier) {
        try {
            return fichier.getBytes();
        } catch (IOException erreur) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "Televersement illisible.", erreur);
        }
    }

    private static ResponseStatusException refus(HttpStatus code, String message) {
        return new ResponseStatusException(code, message);
    }
}
