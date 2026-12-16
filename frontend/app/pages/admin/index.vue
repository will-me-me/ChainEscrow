<template>
  <v-container class="py-10">
    <h1 class="font-display text-h4 font-weight-bold mb-6">Admin</h1>
    <v-row>
      <v-col cols="12" md="6">
        <v-card
          class="pa-6"
          elevation="0"
          rounded="xl"
          border
          to="/admin/reconciliation"
        >
          <v-icon icon="mdi-scale-balance" color="primary" size="32" />
          <div class="font-display text-h6 font-weight-bold mt-3">
            Reconciliation
          </div>
          <div class="text-body-2 text-medium-emphasis">
            Verify MongoDB matches on-chain escrow state.
          </div>
        </v-card>
      </v-col>
      <v-col cols="12" md="6">
        <v-card class="pa-6" elevation="0" rounded="xl" border to="/disputes">
          <v-icon icon="mdi-gavel" color="warning" size="32" />
          <div class="font-display text-h6 font-weight-bold mt-3">Disputes</div>
          <div class="text-body-2 text-medium-emphasis">
            Review and resolve open disputes.
          </div>
        </v-card>
      </v-col>
    </v-row>
  </v-container>
</template>

<script setup lang="ts">
definePageMeta({ middleware: ["auth", "arbitrator"] });
</script>
