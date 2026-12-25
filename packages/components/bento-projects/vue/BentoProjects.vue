<script setup>
import "./BentoProjects.css";

/** Projects in a bento grid. The first project is featured; the border light follows the cursor. */
defineProps({
  title: { type: String, default: "Things I've built" },
  intro: { type: String, default: "" },
  projects: { type: Array, default: () => [] },
});

function glow(event) {
  const rect = event.currentTarget.getBoundingClientRect();
  event.currentTarget.style.setProperty("--mx", `${event.clientX - rect.left}px`);
  event.currentTarget.style.setProperty("--my", `${event.clientY - rect.top}px`);
}
</script>

<template>
  <section v-if="projects.length" class="dfbp" aria-labelledby="dfbp-title">
    <div class="dfbp__wrap">
      <h2 id="dfbp-title" class="dfbp__title">{{ title }}</h2>
      <p v-if="intro" class="dfbp__intro">{{ intro }}</p>
      <ul class="dfbp__grid">
        <li v-for="(p, i) in projects" :key="p.name || i" class="dfbp__item">
          <article class="dfbp__card" @pointermove="glow">
            <div class="dfbp__inner">
              <img v-if="p.image" class="dfbp__img" :src="p.image" alt="" loading="lazy" />
              <span class="dfbp__index" aria-hidden="true">{{ String(i + 1).padStart(2, "0") }}</span>
              <h3 class="dfbp__name">
                <a v-if="p.url" :href="p.url" target="_blank" rel="noreferrer noopener">{{ p.name }} ↗</a>
                <template v-else>{{ p.name }}</template>
              </h3>
              <p v-if="p.description" class="dfbp__desc">{{ p.description }}</p>
              <ul v-if="p.keywords?.length" class="dfbp__tags" aria-label="Technologies"><li v-for="k in p.keywords" :key="k">{{ k }}</li></ul>
            </div>
          </article>
        </li>
      </ul>
    </div>
  </section>
</template>
