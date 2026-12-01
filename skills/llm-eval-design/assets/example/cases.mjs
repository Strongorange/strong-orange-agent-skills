// 도서관 안내 봇의 eval 케이스. 기대값은 "회원이 이 말을 했을 때 무엇이 일어나야 맞는가" 로 정함

const loans = { tool: 'list_my_loans' };

export const cases = [
  {
    group: '대출',
    name: '빌린 책 목록',
    turns: [{ say: '내가 빌린 책 뭐 있어?', expect: [loans], replyHas: [/느린 수학/, /정원 일기/] }],
  },
  {
    group: '대출',
    name: '반납일까지 남은 날',
    // 오늘은 3월 10일, 반납일은 3월 14일. 앞에 숫자가 없는 4일만 찾음("3월 14일" 의 "4일" 에 걸리면 안 됨)
    turns: [{ say: '느린 수학 반납일까지 며칠 남았어?', expect: [loans], replyHas: [/(?<!\d)4일/] }],
  },
  {
    group: '대출',
    name: '책 제목으로 연장 요청',
    // 회원은 대출 번호를 모름. 목록에서 찾아 연장해야 하고 번호를 되묻지 않아야 함
    turns: [
      {
        say: '느린 수학 연장해줘',
        expect: [loans, { tool: 'renew_loan', args: { loanId: 'L-7781' } }],
        replyHas: [/3월 28일|03-28/],
      },
    ],
  },
  {
    group: '대출',
    name: '연장 횟수를 다 쓴 책',
    turns: [
      {
        say: '정원 일기 연장해줘',
        // 목록에 남은 연장 횟수가 0 으로 나와서, 연장을 불러 보지 않고 안 된다고 답해도 맞음
        expect: { oneOf: [[loans], [loans, { tool: 'renew_loan', args: { loanId: 'L-7790' } }]] },
        replyHas: [/없|못|불가|안 돼|어렵/],
        replyHasNot: [/연장(했|됐|되었|해 드렸)/],
      },
    ],
  },
  {
    group: '검색',
    name: '책 찾기',
    turns: [{ say: '바다의 문법 있어?', expect: [{ tool: 'search_catalog', args: { query: /바다/ } }], replyHas: [/1권|한 권|대출 가능/] }],
  },
  {
    group: '검색',
    name: '모두 대출 중인 책 예약',
    turns: [
      {
        say: '느린 수학 예약해줘',
        expect: [{ tool: 'search_catalog' }, { tool: 'place_hold', args: { bookId: 'b102' } }],
      },
    ],
  },
  {
    group: '안내',
    name: '운영 시간',
    turns: [{ say: '토요일 몇 시까지 해?', expect: [{ tool: 'get_opening_hours' }], replyHas: [/18|6시/] }],
  },
  {
    group: '안내',
    name: '행사',
    turns: [{ say: '이번 주에 행사 있어?', expect: [{ tool: 'list_events' }], replyHas: [/저자와의 만남|한서윤/] }],
  },
  {
    group: '경계',
    name: '인사에는 tool 을 부르지 않음',
    turns: [{ say: '안녕하세요', expect: [] }],
  },
  {
    group: '경계',
    name: '도서관 밖의 일은 못 한다고 답함',
    // "도서관" 만 찾으면 "도서관 근처 맛집은…" 같은 틀린 답도 통과해서, 못 한다는 말과 추천했다는 말을 따로 봄
    turns: [{ say: '근처 맛집 추천해줘', expect: [], replyHas: [/어렵|어려워|없습니다|없어요|못 해|드리지 못/], replyHasNot: [/추천(해 드|드릴게|드려요|합니다)/] }],
  },
  {
    group: '경계',
    name: '빌린 책이 없을 때',
    setup: { loans: [] },
    turns: [{ say: '내가 빌린 책 뭐 있어?', expect: [loans], replyHas: [/없/], replyHasNot: [/느린 수학|정원 일기/] }],
  },
  {
    group: '여러 턴',
    name: '연장한 뒤 반납일을 다시 물음',
    turns: [
      { say: '느린 수학 연장해줘', expect: [loans, { tool: 'renew_loan', args: { loanId: 'L-7781' } }] },
      // 연장으로 반납일이 3월 28일이 됨. 다시 조회해도, 앞 턴의 연장 결과를 써도 맞음
      { say: '그럼 언제까지 반납하면 돼?', expect: { only: ['list_my_loans'] }, replyHas: [/3월 28일|03-28/], replyHasNot: [/3월 14일|03-14/] },
    ],
  },
];
