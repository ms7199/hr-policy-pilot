import type { ESLint } from "eslint";

export declare const BANNED: readonly { re: RegExp; why: string }[];
declare const plugin: ESLint.Plugin;
export default plugin;
