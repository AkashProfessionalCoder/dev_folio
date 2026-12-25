<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";
import "./AboutSplit.css";

/** Your story next to a photo, with a few quick facts. */
defineProps({
  title: { type: String, default: "About me" },
  summary: { type: String, default: "" },
  image: { type: String, default: "" },
  name: { type: String, default: "" },
  facts: { type: Array, default: () => [] },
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
  }, { threshold: 0.2 });
  io.observe(root.value);
});
onBeforeUnmount(() => io?.disconnect());
</script>

<template>
  <section ref="root" :class="['dfab', { 'dfab--in': inView }]" aria-labelledby="dfab-title">
    <div class="dfab__wrap">
      <div>
        <p class="dfab__kicker">About</p>
        <h2 id="dfab-title" class="dfab__title">{{ title }}</h2>
        <p v-if="summary" class="dfab__text">{{ summary }}</p>
        <dl v-if="facts.length" class="dfab__facts">
          <div v-for="fact in facts" :key="fact.label" class="dfab__fact">
            <dt>{{ fact.label }}</dt>
            <dd>{{ fact.value }}</dd>
          </div>
        </dl>
      </div>
      <div class="dfab__media">
        <img v-if="image" class="dfab__img" :src="image" :alt="name ? `Portrait of ${name}` : 'Portrait'" loading="lazy" />
        <div v-else class="dfab__placeholder" aria-hidden="true">{{ (name || "?").charAt(0) }}</div>
      </div>
    </div>
  </section>
</template>
