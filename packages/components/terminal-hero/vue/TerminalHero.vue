<script setup>
import { computed } from "vue";
import "./TerminalHero.css";

/** A hero that reads like a terminal session. The typing is pure CSS and stops when motion is off. */
const props = defineProps({
  name: { type: String, default: "Your Name" },
  label: { type: String, default: "" },
  summary: { type: String, default: "" },
  location: { type: String, default: "" },
  user: { type: String, default: "guest" },
  links: { type: Array, default: () => [] },
});

const host = computed(() => (props.name.split(" ")[0] || "home").toLowerCase());
const steps = computed(() =>
  [
    { cmd: "whoami", kind: "name" },
    props.label && { cmd: "cat role.txt", kind: "label" },
    props.summary && { cmd: "cat about.md", kind: "summary" },
    props.links.length && { cmd: "ls links/", kind: "links" },
  ].filter(Boolean),
);
</script>

<template>
  <header class="dfth">
    <div class="dfth__window">
      <div class="dfth__bar" aria-hidden="true">
        <span class="dfth__dot" /><span class="dfth__dot" /><span class="dfth__dot" />
        <span class="dfth__title">{{ user }}@{{ host }}: ~</span>
      </div>
      <div class="dfth__body">
        <div v-for="(s, i) in steps" :key="s.cmd" class="dfth__step" :style="{ '--d': i * 1.4, '--n': s.cmd.length }">
          <span class="dfth__prompt" aria-hidden="true">$ </span>
          <span class="dfth__cmd">{{ s.cmd }}</span>
          <h1 v-if="s.kind === 'name'" class="dfth__name">{{ name }}</h1>
          <p v-else-if="s.kind === 'label'" class="dfth__out">{{ label }}<span v-if="location" class="dfth__muted"> · {{ location }}</span></p>
          <p v-else-if="s.kind === 'summary'" class="dfth__out dfth__muted">{{ summary }}</p>
          <ul v-else class="dfth__links">
            <li v-for="l in links" :key="l.url"><a :href="l.url" target="_blank" rel="noreferrer noopener">{{ (l.network || "link").toLowerCase() }}</a></li>
          </ul>
        </div>
        <div class="dfth__step" :style="{ '--d': steps.length * 1.4, '--n': 0 }" aria-hidden="true">
          <span class="dfth__prompt">$ </span><span class="dfth__cursor" />
        </div>
      </div>
    </div>
  </header>
</template>
