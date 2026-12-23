import { cva } from "class-variance-authority";

export { default as Tabs } from "./Tabs.vue";
export { default as TabsContent } from "./TabsContent.vue";
export { default as TabsList } from "./TabsList.vue";
export { default as TabsTrigger } from "./TabsTrigger.vue";

export const tabsListVariants = cva(
  "seg group/tabs-list",
  {
    variants: {
      variant: { default: "", line: "border-transparent bg-transparent" },
    },
    defaultVariants: { variant: "default" },
  },
);
