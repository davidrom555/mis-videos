# Modelos de ApiMart (api.apimart.ai/v1)

Precios medidos en diciembre 2026: confirmarlos con `apimart.py saldo` antes y después de una tanda de prueba.

## Video
| Alias en apimart.py | Modelo | Precio aprox. | Cuándo usarlo |
|---|---|---|---|
| `wan` | wan3.0-video | 480P: US$0,033–0,042/s · 720P: US$0,066–0,083/s · 1080P: el doble de 720P (publicado, sin medir) | **El elegido por el usuario, en 480P.** Imagen como primer cuadro, audio incluido sin costo extra, 2–30 s. Doc: docs.apimart.ai/en/api-reference/videos/wan3.0-video/generation |
| `omni` | gemini-omni-1.2-flash-ext | US$0,016/s en 360p · US$0,024/s en 720p | Alternativa más barata en 360p. Primer cuadro exacto de la imagen, habla bien rioplatense, 3–10 s, se paga lo justo. |
| `veo` | veo3.1-fast | US$0,60 por toma de 8 s | Escenas de mucho movimiento o calidad de cine. Duración fija 8 s. Puede cambiar la voz entre tomas: describirla siempre igual. |
| `muse` | muse-video-ext | US$0,0024/s (720p) | Lo más barato. La imagen solo guía (no es el primer cuadro exacto), a veces mete gente de más o se come palabras, y bloquea tomas con producto/CTA. Usar para planos sin diálogo importante. |

## Imagen
| Alias | Modelo | Precio | Uso |
|---|---|---|---|
| `banana` | gemini-nano-banana-2.1-ext | ~US$0,014 | Editar con referencias (misma cara en otra escena). El estándar. |
| `gpt` | gpt-image-2 | ~US$0,0085 | Retrato nuevo desde cero, sin referencias. |

## Mañas
- ApiMart pide las imágenes por URL pública: `apimart.py` las sube solo (catbox.moe).
- Error **402** = sin saldo. Error **401** = clave mal copiada.
- Bloqueo del filtro de contenido = no cobra. Reformular (menos explícito) y reintentar.
- Duración por toma con diálogo: palabras / 2,7 + 1,2 s (mín. 3, máx. 10 en omni).
- Encadenar muchas tomas usando el último cuadro de la anterior deforma las caras: cada 2 tomas volver a la imagen original de la escena.
- Una persona que habla por toma. Si hablan dos, el modelo cruza las voces.
- En el prompt: «These are the ONLY words spoken, exactly as written», «No subtitles, no text», y describir acento: «Argentinian Spanish from Buenos Aires (rioplatense, voseo)».
