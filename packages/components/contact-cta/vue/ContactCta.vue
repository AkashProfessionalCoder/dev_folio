<script setup>
import { ref } from "vue";
import "./ContactCta.css";

/** Closing call to action with a copy-email button. */
const props = defineProps({
  title: { type: String, default: "Let's build something together" },
  text: { type: String, default: "" },
  email: { type: String, default: "" },
  links: { type: Array, default: () => [] },
});

const copied = ref(false);
async function copy() {
  try {
    await navigator.clipboard.writeText(props.email);
    copied.value = true;
    setTimeout(() => (copied.value = false), 2000);
  } catch {
    window.location.href = `mailto:${props.email}`;
  }
}
</script>

<template>
  <section class="dfcc" aria-labelledby="dfcc-title">
    <div class="dfcc__card">
      <h2 id="dfcc-title" class="dfcc__title">{{ title }}</h2>
      <p v-if="text" class="dfcc__text">{{ text }}</p>
      <div v-if="email" class="dfcc__actions">
        <a class="dfcc__btn dfcc__btn--primary" :href="`mailto:${email}`">Email me</a>
        <button class="dfcc__btn dfcc__btn--ghost" type="button" aria-live="polite" @click="copy">
          {{ copied ? "Copied ✓" : email }}
        </button>
      </div>
      <ul v-if="links.length" class="dfcc__links">
        <li v-for="link in links" :key="link.url">
          <a :href="link.url" target="_blank" rel="noreferrer noopener">{{ link.network || link.label || link.url }}</a>
        </li>
      </ul>
    </div>
  </section>
</template>
