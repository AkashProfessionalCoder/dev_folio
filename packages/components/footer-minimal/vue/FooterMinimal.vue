<script setup>
import "./FooterMinimal.css";

defineProps({
  name: { type: String, default: "" },
  note: { type: String, default: "" },
  showCredit: { type: Boolean, default: true },
});
const year = new Date().getFullYear();
</script>

<template>
  <footer class="dffm">
    <div class="dffm__wrap">
      <p>© {{ year }} {{ name }}<template v-if="note"> · {{ note }}</template></p>
      <p class="dffm__right">
        <a v-if="showCredit" href="https://github.com/AkashProfessionalCoder/dev_folio">Built with Devfolio</a>
        <a href="#main">Back to top ↑</a>
      </p>
    </div>
  </footer>
</template>
