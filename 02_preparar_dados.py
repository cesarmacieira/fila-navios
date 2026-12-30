"""Junta atracações, cargas e paralisações em uma linha por atracação de navio com carga."""
import json

import polars as pl

from config import ANOS, BRUTOS, HORAS_MAX, HORAS_MIN, NAVEGACAO, PROC, RELATORIOS, TONELADAS_MIN

DATAS = {"Data Chegada": "chegada", "Data Atracação": "atracacao", "Data Início Operação": "inicio_op", "Data Término Operação": "fim_op", "Data Desatracação": "desatracacao"}
NOMES = {"IDAtracacao": "id", "CDTUP": "cod_porto", "IDBerco": "berco", "Berço": "nome_berco", "Porto Atracação": "porto", "Coordenadas": "coord", "Complexo Portuário": "complexo",
         "Tipo da Autoridade Portuária": "autoridade", "Terminal": "terminal", "Tipo de Operação": "tipo_op", "Tipo de Navegação da Atracação": "navegacao",
         "Nacionalidade do Armador": "armador", "Município": "municipio", "SGUF": "uf", "Nº do IMO": "imo"}


def ler(nome: str) -> pl.LazyFrame:
    t = pl.scan_csv(BRUTOS / f"{nome}.txt", separator=";", infer_schema=False, truncate_ragged_lines=True)
    return t.rename({c: c.replace("\ufeff", "") for c in t.collect_schema().names()})


def numero(c: str) -> pl.Expr:
    return pl.col(c).str.replace(",", ".").cast(pl.Float64, strict=False).fill_null(0)


def cargas(ano: int) -> pl.DataFrame:
    """Resumo da carga de cada atracação: quanto, o quê, em que sentido e em quantos contêineres."""
    c = ler(f"{ano}Carga").select(
        id="IDAtracacao", merc="CDMercadoria", natureza="Natureza da Carga", sentido="Sentido", origem="Origem", destino="Destino", acond="Carga Geral Acondicionamento",
        estado="ConteinerEstado", tam="FlagConteinerTamanho", t=numero("VLPesoCargaBruta"), qt=numero("QTCarga"), teu=numero("TEU"))
    emb, cont = pl.col("sentido") == "Embarcados", pl.col("teu") > 0
    g = c.group_by("id").agg(
        t=pl.col("t").sum(), teu=pl.col("teu").sum(), unid=pl.col("qt").filter(cont).sum(), unid_outras=pl.col("qt").filter(~cont).sum(),
        t_emb=pl.col("t").filter(emb).sum(), unid_emb=pl.col("qt").filter(cont & emb).sum(), unid_vazio=pl.col("qt").filter(cont & (pl.col("estado") == "Vazio")).sum(),
        n_merc=pl.col("merc").n_unique(), n_rotas=pl.struct("origem", "destino").n_unique(), t_cont=pl.col("t").filter(cont).sum())

    def principal(chave: str) -> pl.LazyFrame:
        s = c.group_by("id", chave).agg(pl.col("t").sum()).sort("t", descending=True).group_by("id", maintain_order=True)
        return s.agg(pl.col(chave).first(), (pl.col("t").first() / pl.col("t").sum()).alias(f"p_{chave}"), pl.col(chave).get(1, null_on_oob=True).alias(f"{chave}2"))

    for k in ("merc", "natureza", "acond", "origem", "destino"):
        g = g.join(principal(k), on="id", how="left")
    return g.collect()


def paralisacoes(ano: int) -> pl.DataFrame:
    p = ler(f"{ano}TemposAtracacaoParalisacao").select(
        id="IDAtracacao", motivo="DescricaoTempoDesconto", i=pl.col("DTInicio").str.strptime(pl.Datetime, "%d/%m/%Y %H:%M:%S", strict=False), f=pl.col("DTTermino").str.strptime(pl.Datetime, "%d/%m/%Y %H:%M:%S", strict=False))
    p = p.with_columns(h=((pl.col("f") - pl.col("i")).dt.total_seconds() / 3600).clip(0, 720))
    return p.group_by("id").agg(h_parado=pl.col("h").sum(), h_chuva=pl.col("h").filter(pl.col("motivo").str.starts_with("Chuva")).sum()).collect()


def main() -> None:
    partes, funil = [], {}
    for ano in ANOS:
        a = ler(f"{ano}Atracacao").select([pl.col(k).alias(v) for k, v in {**NOMES, **DATAS}.items()]).collect()
        a = a.join(cargas(ano), on="id", how="left").join(paralisacoes(ano), on="id", how="left").with_columns(arquivo=pl.lit(ano))
        partes.append(a)
        print(ano, a.height, flush=True)
    d = pl.concat(partes).with_columns(pl.col(list(DATAS.values())).str.strptime(pl.Datetime, "%d/%m/%Y %H:%M:%S", strict=False))
    horas = lambda f, i: (pl.col(f) - pl.col(i)).dt.total_seconds() / 3600
    d = d.with_columns(horas_berco=horas("desatracacao", "atracacao"), horas_espera=horas("atracacao", "chegada"), horas_operacao=horas("fim_op", "inicio_op"),
                       lat=pl.col("coord").str.split(",").list.get(1, null_on_oob=True).cast(pl.Float64, strict=False), lon=pl.col("coord").str.split(",").list.get(0).cast(pl.Float64, strict=False))
    funil["atracacoes"] = d.height
    d = d.unique("id", keep="last", maintain_order=True)
    funil["sem_repeticao"] = d.height
    # todas as atracações de navegação marítima ficam para medir a ocupação do porto
    d = d.filter(pl.col("navegacao").is_in(NAVEGACAO), pl.col("atracacao").is_not_null(), pl.col("berco").is_not_null())
    funil["navegacao_maritima"] = d.height
    d = d.with_columns(util=(pl.col("tipo_op") == "Movimentação da Carga") & (pl.col("t") >= TONELADAS_MIN) & pl.col("horas_berco").is_between(HORAS_MIN, HORAS_MAX)).with_columns(pl.col("util").fill_null(False))
    com = d.filter((pl.col("tipo_op") == "Movimentação da Carga") & (pl.col("t") >= TONELADAS_MIN))
    funil["com_carga"], funil["uteis"] = com.height, d["util"].sum()
    merc = ler("Mercadoria").select(merc="CDMercadoria", nome_merc="Nomenclatura Simplificada Mercadoria", grupo_merc="Grupo de Mercadoria").unique("merc").collect()
    d = d.join(merc, on="merc", how="left").sort("atracacao")
    d.write_parquet(PROC / "atracacoes.parquet")
    RELATORIOS.joinpath("dados.json").write_text(json.dumps(funil, indent=1, ensure_ascii=False), encoding="utf-8")
    print(funil)


if __name__ == "__main__":
    main()
