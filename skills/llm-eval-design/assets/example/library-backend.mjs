// 도서관 안내 봇이 부르는 가짜 백엔드. 회차마다 새로 만들어 앞 회차의 예약 · 연장이 다음 회차에 남지 않게 함

const BOOKS = [
  { bookId: 'b101', title: '바다의 문법', author: '한서윤', copies: 3, available: 1 },
  { bookId: 'b102', title: '느린 수학', author: '오태린', copies: 2, available: 0 },
  { bookId: 'b103', title: '정원 일기', author: '문가을', copies: 1, available: 1 },
  { bookId: 'b104', title: '바다 건너 온 편지', author: '류하진', copies: 2, available: 2 },
];

const LOANS = [
  { loanId: 'L-7781', bookId: 'b102', title: '느린 수학', dueDate: '2026-03-14', renewalsLeft: 1 },
  { loanId: 'L-7790', bookId: 'b103', title: '정원 일기', dueDate: '2026-03-21', renewalsLeft: 0 },
];

const EVENTS = [
  { date: '2026-03-12', title: '저자와의 만남: 한서윤', place: '2층 강당', seatsLeft: 14 },
  { date: '2026-03-15', title: '어린이 그림책 읽기', place: '1층 어린이실', seatsLeft: 0 },
];

/** `today` 는 봇이 "며칠 남았는지" 를 답할 때 기준이 되는 날 */
export function createLibrary({ today = '2026-03-10', loans = LOANS } = {}) {
  const state = { loans: structuredClone(loans), holds: [] };
  const tools = {
    search_catalog: ({ query }) => {
      const words = String(query).split(/\s+/).filter(Boolean);
      const found = BOOKS.filter((book) => words.some((word) => book.title.includes(word) || book.author.includes(word)));
      return { results: found };
    },
    place_hold: ({ bookId }) => {
      const book = BOOKS.find((one) => one.bookId === bookId);
      if (!book) return { ok: false, reason: 'no_such_book' };
      state.holds.push(bookId);
      return { ok: true, bookId, position: 1 };
    },
    list_my_loans: () => ({ today, loans: state.loans }),
    renew_loan: ({ loanId }) => {
      const loan = state.loans.find((one) => one.loanId === loanId);
      if (!loan) return { ok: false, reason: 'no_such_loan' };
      if (loan.renewalsLeft === 0) return { ok: false, reason: 'no_renewals_left' };
      loan.renewalsLeft -= 1;
      loan.dueDate = '2026-03-28';
      return { ok: true, loanId, newDueDate: loan.dueDate };
    },
    get_opening_hours: () => ({ weekdays: '09:00-21:00', weekend: '10:00-18:00', closed: '매월 둘째 월요일' }),
    list_events: () => ({ events: EVENTS }),
  };
  return {
    state,
    call(name, input) {
      if (!tools[name]) return { ok: false, reason: 'unknown_tool' };
      return tools[name](input ?? {});
    },
  };
}
