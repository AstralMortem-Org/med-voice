<template>
  <NuxtLayout name="default">
    <template #aside>
      <ItemList title="Пацієнти" url="/api/v1/patients/">
        <template #item="{item}">
          <PatientListItem :item="item"/>
        </template>
      </ItemList>
    </template>
    <slot/>
  </NuxtLayout>
</template>
