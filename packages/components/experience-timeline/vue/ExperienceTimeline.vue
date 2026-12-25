<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";
import { formatRange } from "./dates.js";
import "./ExperienceTimeline.css";

/** Roles on a timeline. The line fills as the reader scrolls through the section. */
const props = defineProps({
  title: { type: String, default: "Experience" },
  work: { type: Array, default: () => [] },
});

const list = ref(null);
const progress = ref(0);
const shown = ref(new Set());
let frame = 0;
let io;

function update() {
  frame = 0;
  const rect = list.value.getBoundingClientRect();
  progress.value = Math.min(1, Math.max(0, (window.innerHeight * 0.6 - rect.top) / rect.height));
}
const onScroll = () => { if (!frame) frame = requestAnimationFrame(update); };

onMounted(() => {
  update();
  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", onScroll);
  if ("IntersectionObserver" in window) {
    io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) shown.value = new Set(shown.value).add(e.target.dataset.index);
      });
    }, { threshold: 0.25 });
    list.value.querySelectorAll("[data-index]").forEach((el) => io.observe(el));
  } else {
    shown.value = new Set(props.work.map((_, i) => String(i)));
  }
});
onBeforeUnmount(() => {
  window.removeEventListener("scroll", onScroll);
  window.removeEventListener("resize", onScroll);
  cancelAnimationFrame(frame);
  io?.disconnect();
});
</script>

<template>
  <section class="dfet" aria-labelledby="dfet-title">
    <div class="dfet__wrap">
      <h2 id="dfet-title" class="dfet__title">{{ title }}</h2>
      <ol ref="list" class="dfet__list">
        <span class="dfet__progress" :style="{ '--p': progress }" aria-hidden="true" />
        <li v-for="(job, i) in work" :key="`${job.name}-${i}`" :data-index="i"
            :class="['dfet__item', { 'dfet__item--in': shown.has(String(i)) }]">
          <span class="dfet__when">{{ formatRange(job.startDate, job.endDate) }}</span>
          <h3 class="dfet__role">{{ job.position }}</h3>
          <a v-if="job.url" class="dfet__org" :href="job.url" target="_blank" rel="noreferrer noopener">{{ job.name }}</a>
          <span v-else class="dfet__org">{{ job.name }}</span>
          <p v-if="job.summary" class="dfet__summary">{{ job.summary }}</p>
          <ul v-if="job.highlights?.length" class="dfet__highlights">
            <li v-for="h in job.highlights" :key="h">{{ h }}</li>
          </ul>
        </li>
      </ol>
    </div>
  </section>
</template>
