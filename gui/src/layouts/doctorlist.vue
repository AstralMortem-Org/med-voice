<template>
  <NuxtLayout name="default">
    <template #aside>
      <ItemList title="Лікарі" url="/api/v1/doctors/">
        <template #item="{item}">
          <DoctorListItem :item="item"/>
        </template>
      </ItemList>
    </template>
    <slot/>
  </NuxtLayout>
</template>
