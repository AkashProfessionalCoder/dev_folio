<script setup>
import "./EducationList.css";

/** Degrees as cards, certificates as pills. Either list may be empty. */
defineProps({
  title: { type: String, default: "Education" },
  education: { type: Array, default: () => [] },
  certificates: { type: Array, default: () => [] },
});
const years = (start, end) => [start?.slice(0, 4), end?.slice(0, 4)].filter(Boolean).join(" – ");
</script>

<template>
  <section v-if="education.length || certificates.length" class="dfel" aria-labelledby="dfel-title">
    <div class="dfel__wrap">
      <h2 id="dfel-title" class="dfel__title">{{ title }}</h2>
      <ul v-if="education.length" class="dfel__grid">
        <li v-for="(e, i) in education" :key="`${e.institution}-${i}`">
          <article class="dfel__card">
            <span class="dfel__when">{{ years(e.startDate, e.endDate) }}</span>
            <h3 class="dfel__degree">{{ [e.studyType, e.area].filter(Boolean).join(", ") }}</h3>
            <p class="dfel__school">
              <a v-if="e.url" :href="e.url" target="_blank" rel="noreferrer noopener">{{ e.institution }}</a>
              <template v-else>{{ e.institution }}</template>
            </p>
          </article>
        </li>
      </ul>
      <template v-if="certificates.length">
        <h3 class="dfel__certs-title">Certificates</h3>
        <ul class="dfel__certs">
          <li v-for="c in certificates" :key="c.name" class="dfel__cert">
            <a v-if="c.url" :href="c.url" target="_blank" rel="noreferrer noopener">{{ c.name }}</a>
            <template v-else>{{ c.name }}</template>
            <span>{{ [c.issuer, c.date?.slice(0, 4)].filter(Boolean).join(" · ") }}</span>
          </li>
        </ul>
      </template>
    </div>
  </section>
</template>
