"""Herramienta que consulta las políticas internas (la escribe el equipo)."""

from typing import Annotated

from pydantic import Field

from src.reposicion.config import get_settings
from src.reposicion.contratos import ErrorHerramienta, RespuestaPoliticas, ResultadoConsulta
from src.reposicion.herramientas import herramienta_tipada
from src.reposicion.rag import consultar_politicas, contar_fragmentos
from src.reposicion.servicios import obtener_coleccion

Consulta = Annotated[
    str, Field(min_length=3, max_length=200, description="Texto de la consulta.")
]


@herramienta_tipada  # Ya viene decorada: no la quiten.
def buscar_politicas(
    consultas: Annotated[list[Consulta], Field(min_length=1, max_length=5)],
) -> RespuestaPoliticas | ErrorHerramienta:
    """Busca en las políticas de reposición de Mar y Huerta las reglas que
    corresponden a una o varias preguntas.

    Úsala cuando haya que saber una regla de la empresa: la cobertura mínima de
    un producto, cuándo una reposición es urgente, cuánto pedir, el plazo de
    despacho, qué hacer si se corta el frío, etc. Nunca respondas una regla de
    memoria. `consultas` es una lista de 1 a 5 textos de 3 a 200 caracteres;
    para varios temas envía todas las consultas en una sola llamada, por
    ejemplo ["cobertura mínima de la merluza", "cantidad a reponer de merluza"].
    Devuelve, por cada consulta y en el mismo orden, los fragmentos de política
    más relevantes con su archivo, su sección y su texto. Si una consulta no
    encuentra ninguna política relevante, su lista de fragmentos viene vacía y
    el mensaje lo avisa: en ese caso di que no hay política y no inventes una
    regla. Es de solo lectura.
    """
    coleccion = obtener_coleccion()
    if contar_fragmentos(coleccion) == 0:
        return ErrorHerramienta(
            tipo="sin_resultados",
            mensaje="La base de políticas está vacía: hay que ingerir los documentos.",
        )
    distancia_maxima = get_settings().distancia_maxima
    resultados = [
        ResultadoConsulta(
            consulta=consulta,
            fragmentos=consultar_politicas(
                coleccion, consulta, distancia_maxima=distancia_maxima
            ),
        )
        for consulta in consultas
    ]
    sin_politica = [r.consulta for r in resultados if not r.fragmentos]
    if sin_politica:
        mensaje = (
            "Sin política relevante para: "
            + "; ".join(sin_politica)
            + ". No inventen una regla."
        )
    else:
        mensaje = "Todas las consultas encontraron políticas."
    return RespuestaPoliticas(resultados=resultados, mensaje=mensaje)
