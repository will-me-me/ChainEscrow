<template>
  <div class="hero-gradient">
    <v-container class="py-16">
      <v-row align="center" justify="center">
        <v-col cols="12" md="10" class="text-center fade-up">
          <v-chip
            color="primary"
            variant="tonal"
            class="mb-6"
            prepend-icon="mdi-lock-check"
          >
            Trustless escrow · Base Sepolia
          </v-chip>
          <h1 class="font-display text-h2 font-weight-black mb-4">
            Freelance work,<br />
            <span class="text-gradient">secured on-chain.</span>
          </h1>
          <p
            class="text-h6 text-medium-emphasis mx-auto mb-8"
            style="max-width: 720px"
          >
            ChainEscrow holds client funds in a smart contract and releases them
            milestone-by-milestone. No middlemen. No surprise non-payments.
          </p>
          <div class="d-flex ga-3 justify-center flex-wrap">
            <v-btn
              size="large"
              color="primary"
              to="/register"
              prepend-icon="mdi-rocket-launch"
            >
              Start a project
            </v-btn>
            <v-btn
              size="large"
              variant="outlined"
              to="/login"
              prepend-icon="mdi-login"
            >
              I already have an account
            </v-btn>
          </div>
        </v-col>
      </v-row>

      <v-row class="mt-16">
        <v-col v-for="f in features" :key="f.title" cols="12" md="4">
          <v-card class="glass-card pa-6 h-100" elevation="0">
            <v-avatar :color="f.color" variant="tonal" size="48" class="mb-4">
              <v-icon :icon="f.icon" />
            </v-avatar>
            <div class="font-display text-h6 font-weight-bold mb-2">
              {{ f.title }}
            </div>
            <div class="text-body-2 text-medium-emphasis">{{ f.body }}</div>
          </v-card>
        </v-col>
      </v-row>

      <v-row class="mt-12">
        <v-col cols="12" md="8" class="mx-auto">
          <v-card
            class="pa-8 text-center"
            elevation="0"
            rounded="xl"
            color="grey-lighten-4"
          >
            <div class="font-display text-h5 font-weight-bold mb-2">
              Built for real escrow
            </div>
            <div class="text-body-1 text-medium-emphasis mb-4">
              Funds are held by a Solidity contract — not by us. Payments,
              disputes, and refunds are all enforced by code.
            </div>
            <div class="d-flex justify-center ga-6 flex-wrap">
              <div
                v-for="s in stack"
                :key="s"
                class="text-body-2 text-medium-emphasis"
              >
                <v-icon
                  icon="mdi-check-circle"
                  color="success"
                  size="16"
                  class="mr-1"
                />{{ s }}
              </div>
            </div>
          </v-card>
        </v-col>
      </v-row>
    </v-container>
  </div>
</template>

<script setup lang="ts">
definePageMeta({ layout: "default" });

const features = [
  {
    title: "Milestone escrow",
    body: "Deposits are locked in a smart contract and released only when each milestone is approved.",
    icon: "mdi-lock-outline",
    color: "primary",
  },
  {
    title: "On-chain proof",
    body: "Every funding and release is a verifiable Base Sepolia transaction you can audit any time.",
    icon: "mdi-link-variant",
    color: "secondary",
  },
  {
    title: "Fair disputes",
    body: "Either party can freeze disputed funds. Resolution is enforced by the contract, not a support ticket.",
    icon: "mdi-gavel",
    color: "warning",
  },
];

const stack = ["Nuxt 4", "FastAPI", "MongoDB", "Solidity", "Base Sepolia"];
</script>
