<script setup>
import { onMounted, ref } from "vue";
import "./AuroraHero.css";

/** Full-screen intro with an animated aurora background. */
defineProps({
  name: { type: String, default: "Your Name" },
  label: { type: String, default: "" },
  summary: { type: String, default: "" },
  image: { type: String, default: "" },
  location: { type: String, default: "" },
  ctaLabel: { type: String, default: "See my work" },
  ctaHref: { type: String, default: "#projects" },
  links: { type: Array, default: () => [] },
});

const ready = ref(false);
onMounted(() => requestAnimationFrame(() => (ready.value = true)));
</script>

<template>
  <header :class="['dfah', { 'dfah--ready': ready }]">
    <div class="dfah__sky" aria-hidden="true">
      <span class="dfah__blob dfah__blob--a" />
      <span class="dfah__blob dfah__blob--b" />
      <span class="dfah__blob dfah__blob--c" />
    </div>
    <div class="dfah__grain" aria-hidden="true" />
    <div class="dfah__inner">
      <img v-if="image" class="dfah__avatar dfah__reveal" style="--i: 0" :src="image" :alt="name" width="96" height="96" />
      <p v-if="location" class="dfah__eyebrow dfah__reveal" style="--i: 1">
        <span class="dfah__dot" aria-hidden="true" /> Based in {{ location }}
      </p>
      <h1 class="dfah__name dfah__reveal" style="--i: 2"><span>{{ name }}</span></h1>
      <p v-if="label" class="dfah__label dfah__reveal" style="--i: 3">{{ label }}</p>
      <p v-if="summary" class="dfah__summary dfah__reveal" style="--i: 4">{{ summary }}</p>
      <div class="dfah__actions dfah__reveal" style="--i: 5">
        <a v-if="ctaLabel" class="dfah__btn dfah__btn--primary" :href="ctaHref">{{ ctaLabel }} <span aria-hidden="true">→</span></a>
        <a v-for="link in links.slice(0, 3)" :key="link.url" class="dfah__btn dfah__btn--ghost" :href="link.url"
           target="_blank" rel="noreferrer noopener">{{ link.network || link.label || "Link" }}</a>
      </div>
    </div>
    <span class="dfah__scroll" aria-hidden="true" />
  </header>
</template>
