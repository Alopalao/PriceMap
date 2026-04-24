<template>
  <div class="layout">
    <header class="topbar">
      <h1>PriceMap</h1>
      <nav>
        <RouterLink to="/">Home</RouterLink>
        <RouterLink to="/auth">Login/Register</RouterLink>
        <RouterLink to="/planner">Planner</RouterLink>
        <RouterLink to="/history">History</RouterLink>
        <RouterLink to="/prices">Price History</RouterLink>
        <RouterLink to="/chat">Chat</RouterLink>
      </nav>
    </header>

    <main class="content">
      <RouterView />
    </main>
  </div>
</template>
