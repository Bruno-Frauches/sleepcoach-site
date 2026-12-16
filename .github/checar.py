"""Confere as páginas do site: links internos, HTML bem fechado, CSP, referrer e nada de fora."""
import glob
import os
import sys
from html.parser import HTMLParser

VAZIAS = {"meta", "link", "br", "hr", "img", "input", "source", "wbr"}
# Os endereços que a Play e o app apontam: nunca podem sumir
OBRIGATORIAS = ["index.html", "en.html", "privacidade.html", "privacy.html", "termos.html", "terms.html"]


class Pagina(HTMLParser):
    def __init__(self):
        super().__init__()
        self.pilha, self.links, self.ids, self.metas, self.erros = [], [], set(), set(), []

    def handle_starttag(self, tag, atributos):
        a = dict(atributos)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "meta":
            self.metas.add(a.get("http-equiv") or a.get("name"))
        if tag in ("script", "iframe", "form"):
            self.erros.append(f"<{tag}> não é usado neste site")
        for nome in ("href", "src"):
            if a.get(nome):
                self.links.append(a[nome])
        if tag not in VAZIAS:
            self.pilha.append(tag)

    def handle_endtag(self, tag):
        if tag in VAZIAS:
            return
        if not self.pilha or self.pilha.pop() != tag:
            self.erros.append(f"</{tag}> fora do lugar na linha {self.getpos()[0]}")


def ler(caminho):
    pagina = Pagina()
    with open(caminho, encoding="utf-8") as arquivo:
        pagina.feed(arquivo.read())
    pagina.close()
    return pagina


def main():
    erros = [f"{p}: página obrigatória ausente" for p in OBRIGATORIAS if not os.path.isfile(p)]
    paginas = {p: ler(p) for p in glob.glob("*.html")}
    for nome, pagina in paginas.items():
        erros += [f"{nome}: {e}" for e in pagina.erros]
        if pagina.pilha:
            erros.append(f"{nome}: sem fechar: {pagina.pilha}")
        for meta in ("Content-Security-Policy", "referrer"):
            if meta not in pagina.metas:
                erros.append(f"{nome}: falta a meta {meta}")
        for link in pagina.links:
            if link.startswith(("mailto:", "https://")):
                continue
            arquivo, _, ancora = link.partition("#")
            alvo = arquivo or nome
            if not os.path.isfile(alvo):
                erros.append(f"{nome}: link quebrado: {link}")
            elif ancora and alvo in paginas and ancora not in paginas[alvo].ids:
                erros.append(f"{nome}: âncora que não existe: {link}")
    print("\n".join(erros) or f"{len(paginas)} páginas ok")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
