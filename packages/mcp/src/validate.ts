/** 도구 입력 형식. tools/list 에 그대로 나가는 JSON Schema 이면서 입력 검사에도 쓴다. */
/** 배열 입력의 항목 형식. 지금은 글자 배열만 쓴다. */
export interface ItemSpec {
  type: 'string';
  enum?: readonly string[];
  minLength?: number;
  maxLength?: number;
}

export interface PropertySpec {
  type: 'string' | 'integer' | 'boolean' | 'array';
  description: string;
  enum?: readonly string[];
  minLength?: number;
  maxLength?: number;
  minimum?: number;
  maximum?: number;
  default?: string | number | boolean;
  items?: ItemSpec;
  minItems?: number;
  maxItems?: number;
}

export interface InputSchema {
  type: 'object';
  properties: Record<string, PropertySpec>;
  required: readonly string[];
  additionalProperties: false;
}

/** 입력이 잘못됐을 때. 메시지는 사용자에게 그대로 보여 준다. */
export class ToolInputError extends Error {
  override name = 'ToolInputError';
}

export type ToolArguments = Record<string, string | number | boolean | string[] | undefined>;

const TYPE_NAMES: Record<PropertySpec['type'], string> = { string: '글자', integer: '정수', boolean: '참/거짓(true/false)', array: '글자 배열' };

/** 인자 설명을 오류 끝에 덧붙인다 (설명이 없으면 붙이지 않는다). */
const hint = (spec: PropertySpec): string => (spec.description === '' ? '' : ` 인자 설명: ${spec.description}`);

/** 정수 인자에 넣을 수 있는 범위를 다음에 할 일로 알린다 (형식 오류가 사실만 말하지 않게, 2026-12-11 점검 남은 8건). */
function integerFix(spec: PropertySpec): string {
  const { minimum: min, maximum: max } = spec;
  const range = min !== undefined && max !== undefined ? `${min}~${max} 사이의 정수` : min !== undefined ? `${min} 이상인 정수` : max !== undefined ? `${max} 이하인 정수` : '정수';
  return ` ${range}로 넣어 주세요 (예: ${spec.default ?? min ?? max ?? 1}).${hint(spec)}`;
}

function checkArray(name: string, spec: PropertySpec, value: unknown, required: boolean): string[] {
  if (!Array.isArray(value)) throw new ToolInputError(`'${name}' 값은 ${TYPE_NAMES.array}이어야 합니다. 하나만 넣을 때도 ["값1"]처럼 대괄호로 감싸 주세요 (예: ["값1", "값2"]).${hint(spec)}`);
  if (spec.minItems !== undefined && value.length < spec.minItems) {
    throw new ToolInputError(`'${name}' 값이 비어 있습니다. ${required ? '하나 이상 넣어 주세요.' : '하나 이상 넣거나 이 인자를 빼 주세요.'}${hint(spec)}`);
  }
  if (spec.maxItems !== undefined && value.length > spec.maxItems) {
    throw new ToolInputError(`'${name}' 값이 너무 많습니다 (${value.length}개, 최대 ${spec.maxItems}개). 나눠서 다시 불러 주세요.`);
  }
  const item: PropertySpec = { type: 'string', description: '', ...spec.items };
  return value.map((entry, index) => checkValue(`${name}[${index}]`, item, entry, true) as string);
}

function checkValue(name: string, spec: PropertySpec, value: unknown, required: boolean): string | number | boolean | string[] {
  if (spec.type === 'array') return checkArray(name, spec, value, required);
  if (spec.type === 'string') {
    if (typeof value !== 'string') throw new ToolInputError(`'${name}' 값은 ${TYPE_NAMES.string}여야 합니다. 큰따옴표로 감싼 글자로 넣어 주세요 (예: "${spec.enum?.[0] ?? '값'}").${hint(spec)}`);
    const text = value.trim();
    if (text.length < (spec.minLength ?? 0)) throw new ToolInputError(`'${name}' 값이 비어 있습니다. ${required ? '내용을 넣어 주세요.' : '내용을 넣거나, 쓰지 않을 인자라면 빼 주세요.'}${hint(spec)}`);
    if (spec.maxLength !== undefined && text.length > spec.maxLength) {
      throw new ToolInputError(`'${name}' 값이 너무 깁니다 (${text.length}자, 최대 ${spec.maxLength}자). 줄이거나 나눠서 다시 불러 주세요.`);
    }
    if (spec.enum && !spec.enum.includes(text)) {
      throw new ToolInputError(`'${name}' 값 '${text}'은(는) 쓸 수 없습니다. 쓸 수 있는 값: ${spec.enum.join(', ')}`);
    }
    return text;
  }
  if (spec.type === 'integer') {
    if (typeof value !== 'number' || !Number.isInteger(value)) throw new ToolInputError(`'${name}' 값은 ${TYPE_NAMES.integer}여야 합니다.${integerFix(spec)}`);
    if (spec.minimum !== undefined && value < spec.minimum) throw new ToolInputError(`'${name}' 값은 ${spec.minimum} 이상이어야 합니다.${integerFix(spec)}`);
    if (spec.maximum !== undefined && value > spec.maximum) throw new ToolInputError(`'${name}' 값은 ${spec.maximum} 이하여야 합니다.${integerFix(spec)}`);
    return value;
  }
  if (typeof value !== 'boolean') throw new ToolInputError(`'${name}' 값은 ${TYPE_NAMES.boolean}이어야 합니다. 따옴표 없이 true 또는 false 로 넣어 주세요.${hint(spec)}`);
  return value;
}

/** 입력을 형식에 맞춰 검사하고 기본값을 채운다. 맞지 않으면 한국어 메시지로 ToolInputError 를 낸다. */
export function validateArguments(schema: InputSchema, input: unknown): ToolArguments {
  if (input !== undefined && (input === null || typeof input !== 'object' || Array.isArray(input))) {
    throw new ToolInputError(`입력은 이름과 값으로 된 객체여야 합니다. {"이름": 값} 꼴로 넣어 주세요. 쓸 수 있는 이름: ${Object.keys(schema.properties).join(', ')}`);
  }
  const given = (input ?? {}) as Record<string, unknown>;
  const allowed = Object.keys(schema.properties);
  const unknown = Object.keys(given).filter((name) => !allowed.includes(name));
  if (unknown.length > 0) {
    throw new ToolInputError(`모르는 입력 이름입니다: ${unknown.join(', ')}. 쓸 수 있는 이름: ${allowed.join(', ')}`);
  }
  const result: ToolArguments = {};
  for (const [name, spec] of Object.entries(schema.properties)) {
    const value = given[name];
    if (value === undefined || value === null) {
      if (schema.required.includes(name)) throw new ToolInputError(`'${name}' 값이 필요합니다.${hint(spec)}`);
      if (spec.default !== undefined) result[name] = spec.default;
      continue;
    }
    result[name] = checkValue(name, spec, value, schema.required.includes(name));
  }
  return result;
}
