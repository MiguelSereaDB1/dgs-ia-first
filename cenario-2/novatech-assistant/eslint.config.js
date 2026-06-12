import js from "@eslint/js";
import tseslint from "typescript-eslint";

export default tseslint.config(
    {
        ignores: [
            "dist/**",
            "coverage/**",
            "data/**",
            "docs/**",
            "evidence/**",
            "infra/**",
            "prompts/**",
            "skills/**",
            "specs/**",
        ],
    },
    js.configs.recommended,
    ...tseslint.configs.recommended,
    {
        files: ["src/**/*.ts", "tests/**/*.ts"],
        rules: {
            "no-console": "error",
            "@typescript-eslint/no-explicit-any": "error",
        },
    },
);
