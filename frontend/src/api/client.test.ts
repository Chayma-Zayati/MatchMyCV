import { afterEach, describe, expect, it, vi } from 'vitest'
import { ErreurApi, get, postJson } from './client'

function reponse(status: number, corps?: unknown, json = true): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => {
      if (!json) throw new SyntaxError('ce n est pas du JSON')
      return corps
    },
  } as Response
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('le client HTTP', () => {
  it('ne parle qu a Spring Boot, sur un chemin relatif', async () => {
    const appel = vi.fn().mockResolvedValue(reponse(200, { id: 1 }))
    vi.stubGlobal('fetch', appel)

    await get('/cvs/1')

    expect(appel).toHaveBeenCalledOnce()
    const url = appel.mock.calls[0][0] as string
    expect(url).toBe('/api/cvs/1')
    // Ni FastAPI ni aucun site externe : §15 interdit toute requete sortante.
    expect(url.startsWith('http')).toBe(false)
  })

  it('rend le message du serveur tel quel sur un 422', async () => {
    // Le 422 transporte le message du MOTEUR, qui explique quoi faire. Le
    // reecrire ferait deux textes a maintenir pour un meme refus.
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        reponse(422, {
          status: 422,
          message: 'document probablement scanné ou inexploitable',
          timestamp: '2026-12-06T10:00:00Z',
        }),
      ),
    )

    await expect(postJson('/cvs', {})).rejects.toThrow(
      'document probablement scanné ou inexploitable',
    )
  })

  it('retombe sur un message lisible quand le corps n est pas du JSON', async () => {
    // Cas reel : un 413 pose par le conteneur ne passe pas par le
    // gestionnaire d'erreurs, donc ne rend aucun Probleme.
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(reponse(413, undefined, false)))

    await expect(get('/cvs/1')).rejects.toThrow('5 Mo')
  })

  it('transforme une panne de reseau en erreur de statut 0, pas en plantage', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

    const erreur = await get('/cvs/1').catch((e: unknown) => e)
    expect(erreur).toBeInstanceOf(ErreurApi)
    expect((erreur as ErreurApi).status).toBe(0)
    expect((erreur as ErreurApi).message).toContain('injoignable')
  })

  it('n emploie jamais le vocabulaire interdit par la section 14', async () => {
    const interdits = [
      'non eligible',
      'non éligible',
      'candidature impossible',
      'vous ne pouvez pas postuler',
      'rejet',
    ]

    for (const status of [400, 404, 409, 413, 415, 422, 500, 503]) {
      vi.stubGlobal('fetch', vi.fn().mockResolvedValue(reponse(status, undefined, false)))
      const erreur = (await get('/x').catch((e: unknown) => e)) as ErreurApi
      const message = erreur.message.toLowerCase()
      for (const mot of interdits) {
        expect(message, `statut ${status}`).not.toContain(mot)
      }
    }
  })
})
