import { createContext } from "reka-ui";

// Kept in this browser instead of the original cookie, which every request would carry.
export const SIDEBAR_STORAGE_KEY = "gm-sidebar";
export const SIDEBAR_WIDTH = "16rem";
export const SIDEBAR_WIDTH_MOBILE = "18rem";
export const SIDEBAR_WIDTH_ICON = "3rem";
export const SIDEBAR_KEYBOARD_SHORTCUT = "b";
export const SIDEBAR_MOBILE_BREAKPOINT = 768;

export const [useSidebar, provideSidebarContext] = createContext("Sidebar");
