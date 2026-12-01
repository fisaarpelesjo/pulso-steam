/** Site estático (GitHub Pages). NEXT_PUBLIC_BASE é o subcaminho do repositório. */
const base = process.env.NEXT_PUBLIC_BASE ?? "";
export default {
  output: "export",
  basePath: base,
  images: { unoptimized: true },
  trailingSlash: true,
};
