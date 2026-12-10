// 교육과정 JSON(수 MB)은 TypeScript 가 형식을 추론하지 않게 unknown 으로 받는다. 형식 검사는 pack.ts 가 실행 때 한다.
declare module '*.json' {
  const value: unknown;
  export default value;
}
