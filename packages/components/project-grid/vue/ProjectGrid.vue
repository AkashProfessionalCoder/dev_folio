<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";
import "./ProjectGrid.css";

defineProps({
  title: { type: String, default: "Selected work" },
  intro: { type: String, default: "" },
  projects: { type: Array, default: () => [] },
});

const root = ref(null);
const inView = ref(false);
let io;
onMounted(() => {
  if (!("IntersectionObserver" in window)) return (inView.value = true);
  io = new IntersectionObserver(([e]) => {
    if (e.isIntersecting) {
      inView.value = true;
      io.disconnect();
    }
  }, { threshold: 0.1 });
  io.observe(root.value);
});
onBeforeUnmount(() => io?.disconnect());

/** Tilt the card toward the pointer and move the light with it. */
function tilt(event) {
  const card = event.currentTarget;
  const rect = card.getBoundingClientRect();
  const x = (event.clientX - rect.left) / rect.width;
  const y = (event.clientY - rect.top) / rect.height;
  const strength = Number(getComputedStyle(card).getPropertyValue("--df-motion") || 1) * 8;
  card.style.setProperty("--ry", `${(x - 0.5) * strength}deg`);
  card.style.setProperty("--rx", `${(0.5 - y) * strength}deg`);
  card.style.setProperty("--mx", `${x * 100}%`);
  card.style.setProperty("--my", `${y * 100}%`);
}
function reset(event) {
  event.currentTarget.style.setProperty("--rx", "0deg");
  event.currentTarget.style.setProperty("--ry", "0deg");
}
</script>

<template>
  <section ref="root" :class="['dfpg', { 'dfpg--in': inView }]" aria-labelledby="dfpg-title">
    <div class="dfpg__wrap">
      <div class="dfpg__head">
        <h2 id="dfpg-title" class="dfpg__title">{{ title }}</h2>
        <p v-if="intro" class="dfpg__intro">{{ intro }}</p>
      </div>
      <p v-if="!projects.length" class="dfpg__empty">Projects you add to your profile show up here.</p>
      <ul v-else class="dfpg__grid">
        <li v-for="(project, i) in projects" :key="project.name || i" class="dfpg__item" :style="{ '--i': i }">
          <article class="dfpg__card" @pointermove="tilt" @pointerleave="reset">
            <div class="dfpg__media">
              <img v-if="project.image" :src="project.image" alt="" loading="lazy" />
              <span v-else class="dfpg__monogram" aria-hidden="true">{{ (project.name || "?").slice(0, 2) }}</span>
            </div>
            <div class="dfpg__body">
              <h3 class="dfpg__name">
                <a v-if="project.url" :href="project.url" target="_blank" rel="noreferrer noopener">{{ project.name }}</a>
                <template v-else>{{ project.name }}</template>
              </h3>
              <p v-if="project.description" class="dfpg__desc">{{ project.description }}</p>
              <ul v-if="project.keywords?.length" class="dfpg__tags" aria-label="Technologies">
                <li v-for="k in project.keywords" :key="k" class="dfpg__tag">{{ k }}</li>
              </ul>
            </div>
            <span v-if="project.url" class="dfpg__arrow" aria-hidden="true">→</span>
          </article>
        </li>
      </ul>
    </div>
  </section>
</template>
