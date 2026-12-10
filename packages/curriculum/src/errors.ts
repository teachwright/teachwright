/** 데이터 파일이 없거나 형식이 맞지 않을 때. */
export class CurriculumDataError extends Error {
  override name = 'CurriculumDataError';
}

/** 호출한 쪽이 준 값이 잘못됐을 때 (없는 나라, 빈 검색어 등). 메시지는 사용자에게 그대로 보여 줄 수 있다. */
export class CurriculumInputError extends Error {
  override name = 'CurriculumInputError';
}
