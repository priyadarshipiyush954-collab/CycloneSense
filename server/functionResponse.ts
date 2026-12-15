/** Minimal response surface shared by the independent HTTP functions. */
export interface FunctionResponse {
  setHeader(name: string, value: string): void;
  status(code: number): FunctionResponse;
  json(body: unknown): void;
}
