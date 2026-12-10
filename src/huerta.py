from dataclasses import dataclass, field
from enum import Enum, auto
import os
import sys

import pygame


ANCHO = 960
ALTO = 570
FONDO = (18, 37, 33)
PANEL = (29, 55, 48)
TEXTO = (242, 244, 226)
SECUNDARIO = (188, 211, 188)
ACENTO = (238, 204, 124)
AGUA = (110, 178, 213)
VERDE = (149, 209, 125)
PLAGA = (224, 135, 115)


class EstadoPlaga(Enum):
    EXPLORAR = auto()
    ALIMENTARSE = auto()
    RETIRARSE = auto()


@dataclass
class Parcela:
    humedad: int
    crecimiento: int = 0
    sembrada: bool = False
    refugio: bool = False
    cosechada: bool = False


@dataclass
class Huerta:
    parcelas: list[Parcela] = field(default_factory=lambda: [Parcela(38), Parcela(58), Parcela(76)])
    dia: int = 1
    acciones: int = 3
    estado: EstadoPlaga = EstadoPlaga.EXPLORAR
    objetivo: int | None = None
    refugios: int = 1

    @property
    def cosechas(self) -> int:
        return sum(parcela.cosechada for parcela in self.parcelas)

    def protegida(self, indice: int) -> bool:
        return any(parcela.refugio and abs(i - indice) <= 1 for i, parcela in enumerate(self.parcelas))

    def objetivo_valido(self, indice: int) -> bool:
        parcela = self.parcelas[indice]
        return parcela.sembrada and not parcela.cosechada and not self.protegida(indice)

    def sembrar(self, indice: int) -> str:
        parcela = self.parcelas[indice]
        if parcela.sembrada or parcela.cosechada:
            return "Esta parcela ya tuvo una semilla."
        parcela.sembrada = True
        return "Sembraste una nueva planta."

    def regar(self, indice: int) -> str:
        parcela = self.parcelas[indice]
        parcela.humedad = min(100, parcela.humedad + 24)
        return "Regaste. Una humedad moderada favorece el crecimiento."

    def poner_refugio(self, indice: int) -> str:
        if not self.refugios:
            return "Ya instalaste el refugio disponible."
        self.parcelas[indice].refugio = True
        self.refugios -= 1
        if self.retirar_plaga_sin_objetivo():
            return "El refugio protege la parcela. La plaga se retira."
        return "El refugio protege esta parcela y las dos contiguas."

    def cosechar(self, indice: int) -> str:
        parcela = self.parcelas[indice]
        if parcela.crecimiento < 100 or parcela.cosechada:
            return "Esperá hasta que la planta esté lista."
        parcela.cosechada = True
        self.retirar_plaga_sin_objetivo()
        return "¡Cosecha completa!" if self.cosechas == len(self.parcelas) else "Cosechaste una planta."

    def actuar(self, accion: str, indice: int) -> str:
        if self.cosechas == len(self.parcelas):
            return "Completaste el cantero. R empieza otra partida."
        if self.acciones == 0:
            return "Avanzá al día siguiente para renovar las acciones."
        parcela = self.parcelas[indice]
        operaciones = {
            "sembrar": (not parcela.sembrada and not parcela.cosechada, self.sembrar),
            "regar": (parcela.humedad < 100 and not parcela.cosechada, self.regar),
            "refugio": (self.refugios > 0, self.poner_refugio),
            "cosechar": (parcela.crecimiento == 100 and not parcela.cosechada, self.cosechar),
        }
        valida, ejecutar = operaciones[accion]
        if not valida:
            return "Esa acción no está disponible en esta parcela."
        self.acciones -= 1
        return ejecutar(indice)

    def retirar_plaga_sin_objetivo(self) -> bool:
        if self.objetivo is not None and not self.objetivo_valido(self.objetivo):
            self.objetivo = None
            self.estado = EstadoPlaga.RETIRARSE
            return True
        return False

    def actualizar_plaga(self) -> None:
        if self.retirar_plaga_sin_objetivo():
            return
        if self.estado is EstadoPlaga.RETIRARSE:
            self.estado = EstadoPlaga.EXPLORAR
            return
        if self.estado is EstadoPlaga.EXPLORAR:
            candidatas = [i for i in range(len(self.parcelas)) if self.objetivo_valido(i)]
            if candidatas:
                self.objetivo = max(candidatas, key=lambda i: self.parcelas[i].crecimiento)
                self.estado = EstadoPlaga.ALIMENTARSE

    def avanzar_dia(self) -> str:
        if self.cosechas == len(self.parcelas):
            return "Completaste el cantero. R empieza otra partida."
        self.actualizar_plaga()
        for indice, parcela in enumerate(self.parcelas):
            if parcela.sembrada and not parcela.cosechada and 35 <= parcela.humedad <= 78:
                aumento = 15 if indice == self.objetivo else 30
                parcela.crecimiento = min(100, parcela.crecimiento + aumento)
            parcela.humedad = max(0, parcela.humedad - 16)
        self.dia += 1
        self.acciones = 3
        if self.objetivo is not None:
            return f"La plaga ralentiza el crecimiento de la parcela {self.objetivo + 1}."
        if self.estado is EstadoPlaga.RETIRARSE:
            return "La plaga se retira al perder su objetivo."
        return "La plaga busca una parcela desprotegida."


class PantallaHuerta:
    def __init__(self, pantalla: pygame.Surface) -> None:
        self.pantalla = pantalla
        self.huerta = Huerta()
        self.seleccion = 0
        self.tarjetas = [pygame.Rect(36 + i * 304, 154, 280, 240) for i in range(3)]
        self.indicador = float(self.tarjetas[0].centerx)
        self.titulo = pygame.font.SysFont("sans", 40, bold=True)
        self.fuente = pygame.font.SysFont("sans", 22)
        self.detalle = pygame.font.SysFont("sans", 18)
        self.mensaje = "Sembrá y observá la humedad antes de avanzar el día."
        self.acciones = {
            pygame.K_s: "sembrar", pygame.K_a: "regar", pygame.K_f: "refugio", pygame.K_c: "cosechar"
        }

    def evento(self, evento: pygame.event.Event) -> None:
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for i, tarjeta in enumerate(self.tarjetas):
                if tarjeta.collidepoint(evento.pos):
                    self.seleccion = i
                    break
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key in self.acciones:
            self.mensaje = self.huerta.actuar(self.acciones[evento.key], self.seleccion)
        elif evento.key in (pygame.K_LEFT, pygame.K_RIGHT):
            paso = -1 if evento.key == pygame.K_LEFT else 1
            self.seleccion = max(0, min(len(self.tarjetas) - 1, self.seleccion + paso))
        elif evento.key == pygame.K_RETURN:
            self.mensaje = self.huerta.avanzar_dia()
        elif evento.key == pygame.K_r:
            self.huerta = Huerta()
            self.seleccion = 0
            self.indicador = float(self.tarjetas[0].centerx)
            self.mensaje = "Comenzó una partida nueva."

    def actualizar(self, dt: float) -> None:
        destino = self.tarjetas[self.seleccion].centerx
        self.indicador += (destino - self.indicador) * min(1.0, 10.0 * dt)

    def texto(self, contenido: str, x: int, y: int, fuente: pygame.font.Font, color=TEXTO) -> None:
        self.pantalla.blit(fuente.render(contenido, True, color), (x, y))

    def barra(self, x: int, y: int, valor: int, color: tuple[int, int, int]) -> None:
        pygame.draw.rect(self.pantalla, FONDO, (x, y, 220, 8), border_radius=4)
        if valor > 0:
            pygame.draw.rect(self.pantalla, color, (x, y, round(220 * valor / 100), 8), border_radius=4)

    def dibujar(self) -> None:
        self.pantalla.fill(FONDO)
        self.texto("Guardianes del Cantero", 36, 29, self.titulo)
        estado = f"Día {self.huerta.dia}     Acciones {self.huerta.acciones}/3     Cosechas {self.huerta.cosechas}/3"
        self.texto(estado, 38, 92, self.fuente, SECUNDARIO)
        pygame.draw.circle(self.pantalla, ACENTO, (round(self.indicador), 135), 7)
        for i, tarjeta in enumerate(self.tarjetas):
            parcela = self.huerta.parcelas[i]
            pygame.draw.rect(self.pantalla, PANEL, tarjeta, border_radius=14)
            if i == self.seleccion:
                pygame.draw.rect(self.pantalla, ACENTO, tarjeta, width=2, border_radius=14)
            x, y = tarjeta.x + 24, tarjeta.y + 20
            self.texto(f"Parcela {i + 1}", x, y, self.fuente)
            self.texto(f"Humedad {parcela.humedad} %", x, y + 49, self.detalle, AGUA)
            self.barra(x, y + 77, parcela.humedad, AGUA)
            self.texto(f"Crecimiento {parcela.crecimiento} %", x, y + 105, self.detalle, VERDE)
            self.barra(x, y + 133, parcela.crecimiento, VERDE)
            if parcela.cosechada:
                estado = "Cosechada"
            elif self.huerta.protegida(i):
                estado = "Protegida por un refugio"
            elif self.huerta.objetivo == i:
                estado = "Plaga alimentándose"
            else:
                estado = "Sembrada" if parcela.sembrada else "Lista para sembrar"
            self.texto(estado, x, y + 163, self.detalle, PLAGA if self.huerta.objetivo == i else SECUNDARIO)
        self.texto(self.mensaje, 36, 419, self.fuente, TEXTO)
        pygame.draw.line(self.pantalla, PANEL, (36, 466), (924, 466), width=2)
        self.texto("Flechas o clic: elegir parcela     S: sembrar     A: regar     F: refugio     C: cosechar", 36, 489, self.detalle, SECUNDARIO)
        self.texto("Enter: avanzar un día     R: reiniciar     Esc: salir", 36, 522, self.detalle, SECUNDARIO)


def main() -> None:
    pygame.init()
    pygame.display.set_caption("Guardianes del Cantero")
    vista = PantallaHuerta(pygame.display.set_mode((ANCHO, ALTO)))
    reloj = pygame.time.Clock()
    activo = True
    while activo:
        dt = reloj.tick(60) / 1000.0
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT or (evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE):
                activo = False
                break
            vista.evento(evento)
        vista.actualizar(dt)
        vista.dibujar()
        pygame.display.flip()
    pygame.quit()


def probar_arranque() -> None:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    pygame.init()
    try:
        pantalla = pygame.display.set_mode((ANCHO, ALTO))
        vista = PantallaHuerta(pantalla)
        vista.evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_s))
        vista.evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
        vista.actualizar(1 / 60)
        vista.dibujar()
        pygame.display.flip()
        if vista.huerta.dia != 2 or not vista.huerta.parcelas[0].sembrada:
            raise RuntimeError("La prueba de arranque no pudo sembrar y avanzar el día.")
    finally:
        pygame.quit()


if __name__ == "__main__":
    if "--smoke-test" in sys.argv:
        probar_arranque()
    else:
        main()
