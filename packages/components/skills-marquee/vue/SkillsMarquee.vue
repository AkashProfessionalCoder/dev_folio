<script setup>
import { computed } from "vue";
import "./SkillsMarquee.css";

/** Skills that glide past. Each row is drawn twice so the loop is seamless; the copy is hidden from screen readers. */
const props = defineProps({
  title: { type: String, default: "Tools I work with" },
  skills: { type: Array, default: () => [] },
});

const names = computed(() => props.skills.flatMap((s) => (s.keywords?.length ? s.keywords : [s.name])).filter(Boolean));
const rows = computed(() => {
  const half = Math.ceil(names.value.length / 2);
  return [names.value.slice(0, half), names.value.slice(half)].filter((r) => r.length);
});
</script>

<template>
  <section v-if="names.length" class="dfsm" aria-labelledby="dfsm-title">
    <h2 id="dfsm-title" class="dfsm__title">{{ title }}</h2>
    <p class="dfsm__sr">{{ names.join(", ") }}</p>
    <div class="dfsm__track" aria-hidden="true">
      <div v-for="(row, r) in rows" :key="r" :class="['dfsm__row', { 'dfsm__row--reverse': r % 2 }]">
        <span v-for="n in row" :key="n" class="dfsm__chip">{{ n }}</span>
        <span v-for="n in row" :key="`dup-${n}`" class="dfsm__chip dfsm__dup">{{ n }}</span>
      </div>
    </div>
  </section>
</template>
