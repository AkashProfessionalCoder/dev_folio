<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";
import "./StatsCounter.css";

/** Counts from 0 to the final value once the band is in view. Without JavaScript the final numbers show. */
const props = defineProps({ stats: { type: Array, default: () => [] } });

const root = ref(null);
const shown = ref(props.stats.map((s) => Number(s.value) || 0));
let io;
let frame;
const format = (n) => (Number.isInteger(n) ? n.toLocaleString() : n.toFixed(1));

function run() {
  const motion = Number(getComputedStyle(document.documentElement).getPropertyValue("--df-motion") || 1);
  if (motion === 0 || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const targets = props.stats.map((s) => Number(s.value) || 0);
  const duration = 1400 / Math.max(motion, 0.4);
  const start = performance.now();
  const tick = (now) => {
    const t = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    shown.value = targets.map((v) => (Number.isInteger(v) ? Math.round(v * eased) : v * eased));
    if (t < 1) frame = requestAnimationFrame(tick);
  };
  frame = requestAnimationFrame(tick);
}

onMounted(() => {
  if (!root.value || !("IntersectionObserver" in window)) return;
  io = new IntersectionObserver(([e]) => {
    if (e.isIntersecting) {
      run();
      io.disconnect();
    }
  }, { threshold: 0.4 });
  io.observe(root.value);
});
onBeforeUnmount(() => {
  io?.disconnect();
  cancelAnimationFrame(frame);
});
</script>

<template>
  <section v-if="stats.length" class="dfsc" aria-label="Highlights">
    <ul ref="root" class="dfsc__grid">
      <li v-for="(s, i) in stats" :key="s.label" class="dfsc__item">
        <span class="dfsc__value">{{ format(shown[i] ?? 0) }}{{ s.suffix }}</span>
        <span class="dfsc__label">{{ s.label }}</span>
      </li>
    </ul>
  </section>
</template>
