import js from "@eslint/js";
import ts from "typescript-eslint";
import hooks from "eslint-plugin-react-hooks";
import a11y from "eslint-plugin-jsx-a11y";
import globals from "globals";

const typed = ["{src,server,shared,api,tests}/**/*.{ts,tsx}", "server.ts", "vite.config.ts"];
export default [
  { ignores: ["frontend/**", "dist/**", "coverage/**", "**/.venv/**"] },
  js.configs.recommended,
  { files: ["**/*.{js,jsx,mjs,ts,tsx}"], rules: {
    eqeqeq: ["error", "always", { null: "ignore" }], "no-implicit-globals": "error",
    "no-return-assign": "error", "no-unused-vars": ["error", { argsIgnorePattern: "^_" }],
  } },
  { files: ["src/**/*.{jsx,tsx,ts}"], languageOptions: { globals: globals.browser } },
  { files: ["*.{ts,mjs}", "{api,server,tests,scripts}/**/*.{ts,mjs}"],
    languageOptions: { globals: globals.node } },
  ...ts.configs.recommended.map(config => ({ ...config, files: typed })),
  { files: typed, languageOptions: { parserOptions: { project: "./tsconfig.json" } },
    rules: {
      "@typescript-eslint/no-floating-promises": "error",
      "@typescript-eslint/no-unused-vars": ["error", { argsIgnorePattern: "^_" }],
    } },
  // node:test owns completion and exit status for test registrations.
  { files: ["tests/*.test.ts"], rules: {
    "@typescript-eslint/no-floating-promises": ["error", {
      allowForKnownSafeCalls: [{ from: "package", package: "@types/node", name: "test" }],
    }],
  } },
  { files: ["src/**/*.jsx"], languageOptions: { parser: ts.parser },
    plugins: { "@typescript-eslint": ts.plugin },
    rules: { "no-unused-vars": "off", "@typescript-eslint/no-unused-vars": "error" } },
  { files: ["**/*.{jsx,tsx}"], languageOptions: { parserOptions: { ecmaFeatures: { jsx: true } } },
    plugins: { "jsx-a11y": a11y, "react-hooks": hooks },
    rules: { ...a11y.flatConfigs.recommended.rules, "react-hooks/rules-of-hooks": "error",
      "react-hooks/exhaustive-deps": "error" } },
];
