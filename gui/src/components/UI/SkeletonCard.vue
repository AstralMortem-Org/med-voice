<template>
  <UCard :ui="{body: 'space-y-4'}">
    <USkeleton v-for="i in 4" :key="i" class="h-10 w-full"/>
  </UCard>
</template>
