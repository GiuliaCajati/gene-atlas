(function () {
  "use strict";
  const cache = new Map();
  async function loadChromosome(chromosome) {
    const embedded = document.getElementById("gene-records-" + chromosome);
    if (embedded) {
      const binary = atob(embedded.textContent.trim());
      const bytes = Uint8Array.from(binary, c => c.charCodeAt(0));
      const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
      return new Response(stream).json();
    }
    const manifest = JSON.parse(document.getElementById("gene-detail-manifest").textContent);
    const path = manifest[chromosome];
    if (!path) throw new Error("Missing chromosome data");
    const response = await fetch(path);
    if (!response.ok) throw new Error("Gene records could not be loaded");
    return response.json();
  }

  window.atlasGeneDetails = function (geneId) {
    const chromosome = window.atlasFindGene(geneId)?.[0]?.id;
    if (!chromosome) return Promise.reject(new Error("Unknown gene"));
    if (cache.has(chromosome)) return cache.get(chromosome);
    const pending = loadChromosome(chromosome);
    cache.set(chromosome, pending);
    // Keep a handful of recently opened chromosomes in memory on mobile.
    if (cache.size > 4) cache.delete(cache.keys().next().value);
    pending.catch(() => {
      if (cache.get(chromosome) === pending) cache.delete(chromosome);
    });
    return pending;
  };
}());
