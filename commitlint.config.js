export default {
  extends: ['@commitlint/config-conventional'],

  rules: {
    // 提交类型不能为空
    'type-empty': [2, 'never'],

    // 提交描述不能为空
    'subject-empty': [2, 'never'],

    // 提交信息最大长度
    'header-max-length': [2, 'always', 100],

    // 允许中文提交描述
    'subject-case': [0],

    // 支持的提交类型
    'type-enum': [
      2,
      'always',
      [
        'feat',
        'fix',
        'docs',
        'style',
        'refactor',
        'perf',
        'test',
        'build',
        'ci',
        'chore',
        'revert',
      ],
    ],
  },
}
