<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";
import "./GlassNav.css";

/** Sticky navigation that highlights the section in view. */
const props = defineProps({
  name: { type: String, default: "Portfolio" },
  items: { type: Array, default: () => [] },
  resumeUrl: { type: String, default: "" },
});

const open = ref(false);
const scrolled = ref(false);
const active = ref("");
let io;
const onScroll = () => (scrolled.value = window.scrollY > 24);

onMounted(() => {
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });
  const targets = props.items.map((i) => i.href?.startsWith("#") && document.querySelector(i.href)).filter(Boolean);
  if (targets.length && "IntersectionObserver" in window) {
    io = new IntersectionObserver(
      (entries) => entries.forEach((e) => e.isIntersecting && (active.value = `#${e.target.id}`)),
      { rootMargin: "-45% 0px -50% 0px" },
    );
    targets.forEach((t) => io.observe(t));
  }
});
onBeforeUnmount(() => {
  window.removeEventListener("scroll", onScroll);
  io?.disconnect();
});
</script>

<template>
  <nav :class="['dfgn', { 'dfgn--scrolled': scrolled, 'dfgn--open': open }]" aria-label="Main">
    <a class="dfgn__brand" href="#main">{{ name }}</a>
    <button class="dfgn__toggle" type="button" :aria-expanded="open" aria-controls="dfgn-list" @click="open = !open">
      <span class="dfgn__bars" />
      <span style="position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0)">Menu</span>
    </button>
    <ul id="dfgn-list" class="dfgn__list">
      <li v-for="item in items" :key="item.href">
        <a class="dfgn__link" :href="item.href" :aria-current="active === item.href" @click="open = false">{{ item.label }}</a>
      </li>
      <li v-if="resumeUrl"><a class="dfgn__cta" :href="resumeUrl" target="_blank" rel="noreferrer noopener">Résumé</a></li>
    </ul>
  </nav>
</template>
