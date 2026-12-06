/*
 * 画面上压的字：中文、西语、英语三份（剧本第 3 节分镜表和 3.1）。场景按地址里的 ?text=zh|es|en 取哪一份。
 * 西语是草稿，要请西语母语者看过才能用（剧本第 7 节第 17 条）；找到人之前英→西版只出英语字那一套。
 * 中文版不用「最快」「最准」「第一」这类绝对化用语。标语西语版也用 Catch every line.（第 7 节第 19 条）。
 */
window.TEXT = {
  zh: {
    a1: '英文会议，手机放旁边。',
    badge: '真机实录，未加速',
    a3: '话音刚落，字幕就到。',
    a4: '翻译紧跟在每一句下面。',
    b3: '把手机放在电脑旁边，点「开始」。',
    b5: '只出字幕和翻译，不提示答案。',
    b6: '面试：每个问题都跟得上。',
    b7: '60 种语言',
    b7badge: '同一句话，每种语言各识别一次，剪在一起',
    b8: ['人名、术语先加上', '锁屏后继续', '导出，带时间戳'],
    tagline: '每一句，都跟得上。',
    small: '每天免费 3 分钟 · 不用注册 · 需要 iOS 18 或更高版本',
    aiVoice: '英语配音为 AI 合成',   // 片尾小字 2 的后半句（剧本第三版 3.3）；只在有声版出（&audio=1），前半句「真机实录」等真机实录有了再加
    badgeFile: 'app-store-zh-Hans.svg',
    lane: { speech: '她在说', caps: '手机上', source: '英文字幕', target: '中文翻译', end: '说完', sec: '秒' },
    placeholder: '占位，非真实速度',
    placeholderSub: '不能拿去发布',
  },
  es: {
    a1: 'En una reunión en inglés, deja tu iPhone al lado.',
    badge: 'Grabado en un iPhone real. Sin acelerar.',
    a3: 'Termina de hablar. Los subtítulos ya están.',
    a4: 'La traducción aparece justo debajo de cada frase.',
    b3: 'Pon tu iPhone junto a la computadora. Toca Start.',
    b5: 'Solo subtítulos y traducción. No sugiere respuestas.',
    b6: 'Entrevistas: sigue cada pregunta.',
    b7: '60 idiomas',
    b7badge: 'La misma frase, reconocida una vez por idioma. Editado.',
    b8: ['Añade nombres y términos', 'Sigue con la pantalla bloqueada', 'Exporta con marcas de tiempo'],
    tagline: 'Catch every line.',
    small: 'Gratis 3 minutos al día · Sin cuenta · Requiere iOS 18 o posterior',
    aiVoice: 'Voces en inglés generadas con IA',
    badgeFile: 'app-store-en.svg',   // 仓库里没有西语徽章，先用英文的（剧本：只用 website/static/badges/ 里已有的）
    lane: { speech: 'Habla', caps: 'En el iPhone', source: 'Subtítulos', target: 'Traducción', end: 'Termina', sec: 's' },
    placeholder: 'Provisional · velocidad no real',     // 占位标记（2026-12-06 起各语言版写自己的话；西语草稿）
    placeholderSub: 'No publicar',
  },
  en: {
    a1: 'In an English meeting, set your iPhone beside you.',
    badge: 'Real iPhone recording. Not sped up.',
    a3: 'She stops talking. The captions are there.',
    a4: 'The translation follows right under each line.',
    b3: 'Set your iPhone next to your computer. Tap Start.',
    b5: "Captions and translation only. It doesn't suggest answers.",
    b6: 'Interviews: keep up with every question.',
    b7: '60 languages',
    b7badge: 'Same sentence, recognized once per language. Edited together.',
    b8: ['Add names and terms', 'Keeps going when the screen locks', 'Export with timestamps'],
    tagline: 'Catch every line.',
    small: 'Free for 3 minutes a day · No account needed · Requires iOS 18 or later',
    aiVoice: 'English voices are AI-generated',
    badgeFile: 'app-store-en.svg',
    lane: { speech: 'Speaking', caps: 'On iPhone', source: 'Captions', target: 'Translation', end: 'Stops', sec: 's' },
    placeholder: 'Placeholder · not real speed',
    placeholderSub: 'Do not publish',
  },
};

/* 第四版（docs/marketing/video/script-v4.md 4.5）改的和新加的字：开会一段的 T1～T4、T8，餐厅一段的 T5～T7，角标 K，时间条轨名。西语是草稿。
   服务员 Sam 第四版是女性：T6、轨名都写「她」。3d/tools/overlay.html 用。 */
window.TEXT_V4 = {
  zh: { t1: '英文会议，手机立在屏幕前。', t2: '她说得很快，字幕跟着到。', t3: '翻译紧跟在每一句下面。', t4: '问到你了。你看懂了。',
        t8: '然后，你自己答。', k: '真机实录，未加速',
        t5: '出门点餐，也一样。', t6: '看一眼，就知道她说了什么。', t7: '它只帮你听懂，开口的还是你。',
        lane: { speech: '她在说', caps: '手机上' } },
  en: { t1: 'In an English meeting, stand your iPhone in front of the screen.', t2: 'She talks fast. The captions keep up.',
        t3: 'The translation follows right under each line.', t4: 'Your turn. You caught the question.',
        t8: 'Then you answer, in your own words.', k: 'Real iPhone recording. Not sped up.',
        t5: 'Ordering at a restaurant works the same way.', t6: 'One glance, and you know what she said.',
        t7: 'It only helps you understand. You do the talking.', lane: { speech: "She's speaking", caps: 'On the phone' } },
  es: { t1: 'En una reunión en inglés, pon tu iPhone delante de la pantalla.', t2: 'Habla rápido. Los subtítulos le siguen el ritmo.',
        t3: 'La traducción aparece justo debajo de cada frase.', t4: 'Te toca. Entendiste la pregunta.',
        t8: 'Y respondes tú.', k: 'Grabado en un iPhone real. Sin acelerar.',
        t5: 'Al pedir en un restaurante, igual.', t6: 'Una mirada y sabes lo que dijo.', t7: 'Solo te ayuda a entender. Hablas tú.',
        lane: { speech: 'Ella habla', caps: 'En el teléfono' } },
};

/* 占位手机画面（没有真机录屏时）用的 App 界面字，照 App 自己的语言包（Localizable.xcstrings）。
   英→中录制用中文界面，英→西用英文界面（剧本第 7 节第 6 条）。 */
window.APPUI = {
  'zh-Hans': { live: '实时', listening: '正在听…开始说话吧', stop: '停止', left: '剩余时长', pair: { zh: '英语 → 简体中文', es: '英语 → 西班牙语' } },
  en: { live: 'Live', listening: 'Listening… start talking', stop: 'Stop', left: 'Time left', pair: { zh: 'English → Chinese (Simplified)', es: 'English → Spanish' } },
};
