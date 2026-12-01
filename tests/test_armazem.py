"""Ordem dos modelos, renderização do projeto e testes de dados, com um cliente BigQuery falso."""
import json

from pulso import armazem, coleta


class ClienteFalso:
    def __init__(self, linhas_por_teste=None):
        self.consultas = []
        self.linhas_por_teste = linhas_por_teste or {}

    def query(self, sql):
        self.consultas.append(sql)
        cliente = self

        class Job:
            def result(self_inner):
                for nome, linhas in cliente.linhas_por_teste.items():
                    if nome in sql:
                        return linhas
                return []
        return Job()


def _modelos(tmp_path):
    for camada, nomes in {"staging": ["02_b", "01_a"], "marts": ["01_c"], "testes": ["unico"]}.items():
        (tmp_path / camada).mkdir()
        for nome in nomes:
            (tmp_path / camada / f"{nome}.sql").write_text(f"-- {nome}\nSELECT * FROM `{{{{projeto}}}}.x`", encoding="utf-8")
    return tmp_path


def test_modelos_rodam_por_camada_e_numero_com_o_projeto(tmp_path):
    raiz = _modelos(tmp_path)
    cliente = ClienteFalso()

    feitos = armazem.executar_modelos(cliente, "meu-proj", raiz)

    assert feitos == ["staging/01_a", "staging/02_b", "marts/01_c"]
    assert all("`meu-proj.x`" in sql for sql in cliente.consultas)


def test_teste_de_dados_conta_linhas_que_violam(tmp_path):
    raiz = _modelos(tmp_path)
    assert armazem.testar_dados(ClienteFalso(), "p", raiz) == {"unico": 0}
    assert armazem.testar_dados(ClienteFalso({"unico": [1, 2]}), "p", raiz) == {"unico": 2}


def test_ndjson_converte_booleanos(tmp_path):
    conn = coleta.abrir(tmp_path / "p.db")
    conn.execute("INSERT INTO loja VALUES (1,'br','2026-12-01','X',1,'[]','',0,'BRL',10,5,50,NULL,NULL)")
    linha = json.loads(armazem.ndjson(conn, "loja").decode().strip())
    assert linha["gratuito"] is True and linha["em_breve"] is False


def test_modelos_reais_existem_e_usam_o_projeto():
    arquivos = armazem.arquivos_sql()
    assert arquivos, "nenhum modelo SQL"
    for arquivo in arquivos:
        sql = arquivo.read_text(encoding="utf-8")
        assert "{{projeto}}" in sql and "CREATE OR REPLACE" in sql.upper(), arquivo.name



class ClienteML:
    def __init__(self, horas):
        self.horas, self.consultas = horas, []

    def query(self, sql):
        self.consultas.append(sql)
        from datetime import datetime, timezone
        horas = self.horas

        class Job:
            def result(self_inner):
                if "COUNT(DISTINCT coletado_em)" in sql:
                    return [{"n": horas}]
                if "ML.FORECAST" in sql:
                    return [{"appid": 730, "hora": datetime(2026, 12, 5, 10, tzinfo=timezone.utc),
                             "previsto": -5.0, "minimo": -20.0, "maximo": 100.0}]
                return []
        return Job()


def test_previsao_espera_historico_e_guarda_no_sqlite(tmp_path):
    conn = coleta.abrir(tmp_path / "p.db")
    cliente = ClienteML(horas=10)
    assert armazem.prever(conn, cliente, "p", "2026-12-05") == 0
    assert not any("CREATE OR REPLACE MODEL" in c for c in cliente.consultas)

    cliente = ClienteML(horas=100)
    assert armazem.prever(conn, cliente, "p", "2026-12-05") == 1
    assert any("ARIMA_PLUS" in c for c in cliente.consultas)
    linha = conn.execute("SELECT * FROM previsoes").fetchone()
    assert (linha["appid"], linha["previsto"], linha["minimo"]) == (730, 0.0, 0.0)   # sem jogador negativo
