/// <reference types="vite/client" />

// .vue 파일을 TypeScript가 모듈로 인식하게 해주는 shim
declare module '*.vue' {
  import type { DefineComponent } from 'vue'
  const component: DefineComponent<Record<string, unknown>, Record<string, unknown>, unknown>
  export default component
}
