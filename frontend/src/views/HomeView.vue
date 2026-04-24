<template>
  <section class="hero">
    <div class="hero-copy">
      <p class="eyebrow">PriceMap Demo</p>
      <h1>Shop groceries with confidence against price swings</h1>
      <p>
        Create your list with visual item cards, compare mock store prices, and get a savings plan
        before you leave home.
      </p>
      <div class="hero-actions">
        <RouterLink to="/auth" class="button primary">Register / Login</RouterLink>
        <RouterLink to="/planner" class="button ghost">Open Planner</RouterLink>
      </div>
    </div>
    <div class="hero-panel">
      <h3>How it works</h3>
      <ol>
        <li>Create account with your home address.</li>
        <li>Select products by picture and quantity.</li>
        <li>Generate a mixed-store savings plan.</li>
        <li>Save your purchase into history.</li>
      </ol>
    </div>
  </section>
</template>
