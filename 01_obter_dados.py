"""Baixa as tabelas do Estatístico Aquaviário da ANTAQ (2018 a junho de 2025), cerca de 3,3 GB já descompactados.

O servidor da agência estava fora do ar em dezembro de 2026. Por isso, a fonte é uma cópia pública e sem alteração,
guardada no Zenodo. O arquivo é lido por partes: só as tabelas usadas são baixadas. Pode ser interrompido e retomado.
"""
import io
import re
import shutil
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import PurePosixPath

from config import ANOS, BRUTOS, FONTE

USADAS = re.compile(rf"raw/({'|'.join(map(str, ANOS))})/\1(Atracacao|TemposAtracacaoParalisacao|Carga)\.txt$|raw/categories/.*Mercadoria\.txt$|raw/metadata/.*txt$")


class ZipRemoto(io.RawIOBase):
    """Arquivo remoto lido por faixas de bytes."""

    def __init__(self, url: str):
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": "bytes=0-0"}), timeout=60) as r:
            self.url, self.tamanho = r.url, int(r.headers["Content-Range"].split("/")[1])
        self.pos = 0

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, n, de=0):
        self.pos = {0: n, 1: self.pos + n, 2: self.tamanho + n}[de]
        return self.pos

    def readinto(self, destino):
        n = min(len(destino), self.tamanho - self.pos)
        if n <= 0:
            return 0
        for tentativa in range(6):
            try:
                pedido = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{self.pos + n - 1}"})
                dados = urllib.request.urlopen(pedido, timeout=120).read()
                break
            except OSError:
                if tentativa == 5:
                    raise
                time.sleep(3 * (tentativa + 1))
        destino[:len(dados)] = dados
        self.pos += len(dados)
        return len(dados)


def abrir() -> zipfile.ZipFile:
    return zipfile.ZipFile(io.BufferedReader(ZipRemoto(FONTE), 8 << 20))


def baixar(nomes: list[str]) -> None:
    z = abrir()
    for nome in nomes:
        saida = BRUTOS / PurePosixPath(nome).name
        if saida.exists():
            continue
        parcial = saida.with_suffix(".parcial")
        with z.open(nome) as a, open(parcial, "wb") as b:
            shutil.copyfileobj(a, b, 8 << 20)
        parcial.replace(saida)
        print(saida.name, f"{saida.stat().st_size / 1e6:.0f} MB", flush=True)


def main() -> None:
    BRUTOS.mkdir(parents=True, exist_ok=True)
    nomes = [n for n in abrir().namelist() if USADAS.search(n)]
    with ThreadPoolExecutor(4) as e:
        list(e.map(baixar, [nomes[i::4] for i in range(4)]))
    print("tabelas:", len(nomes))


if __name__ == "__main__":
    main()
