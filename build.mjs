// Gera o site estático em dist/ a partir de docs/index.html (Observable Notebook Kit).
//
// Por padrão, o Notebook Kit importa d3, htl, Inputs e os pacotes "npm:" do CDN esm.sh
// no navegador do visitante. Este script os empacota a partir de node_modules, para que a
// página publicada no GitHub Pages funcione sem depender de CDN (ex.: no dia da
// apresentação). Pacotes não listados em AUTO_HOSPEDADOS continuam vindo do esm.sh, se usados.
import {fileURLToPath} from "node:url";
import {build} from "vite";
import {config, observable} from "@observablehq/notebook-kit/vite";

const AUTO_HOSPEDADOS = new Set([
  "d3",
  "d3-dsv",
  "d3-sankey",
  "htl",
  "topojson-client",
  "@observablehq/inputs"
]);

const CSS_INPUTS = "https://esm.sh/@observablehq/inputs/dist/index.css";
const CSS_INPUTS_LOCAL = fileURLToPath(import.meta.resolve("@observablehq/inputs/dist/index.css"));

function autoHospedar() {
  return {
    name: "auto-hospedar-esm-sh",
    enforce: "pre",
    // A folha de estilo dos Inputs também é importada do esm.sh (via @import em CSS).
    transform(code, id) {
      if (id.endsWith(".css") && code.includes(CSS_INPUTS)) {
        return code.replace(CSS_INPUTS, CSS_INPUTS_LOCAL);
      }
      return null;
    },
    async resolveId(id, importer, options) {
      if (!id.startsWith("https://esm.sh/")) return null;
      const caminho = id.slice("https://esm.sh/".length).split("?")[0];
      const partes = caminho.split("/");
      const escopo = partes[0].startsWith("@");
      let nome = escopo ? partes.slice(0, 2).join("/") : partes[0];
      const resto = partes.slice(escopo ? 2 : 1).join("/");
      nome = nome.replace(/(?!^)@[^/]*$/, ""); // remove a versão: d3-sankey@0.12.3 -> d3-sankey
      if (!AUTO_HOSPEDADOS.has(nome)) return {id, external: true};
      const resolvido = await this.resolve(resto ? `${nome}/${resto}` : nome, importer, {
        ...options,
        skipSelf: true
      });
      return resolvido ?? {id, external: true};
    }
  };
}

await build({
  ...config(),
  plugins: [autoHospedar(), observable({template: "docs/template.html"})],
  root: "docs",
  base: "./",
  publicDir: false,
  build: {
    outDir: "../dist",
    emptyOutDir: true,
    rollupOptions: {input: ["docs/index.html"]}
  }
});
