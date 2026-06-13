/**
 * Virtual AI Tutor - 前端逻辑
 * 纯原生 JS，无框架依赖
 */

document.addEventListener('DOMContentLoaded', () => {

    // ===== 状态 =====
    const state = {
        topic: '',
        level: 'beginner',
        syllabus: '',
        currentLesson: 1,
        busy: false
    };

    // ===== DOM 引用 =====
    const $ = (id) => document.getElementById(id);
    const el = {
        topic: $('topic'),
        level: $('level'),
        btnGenerate: $('btn-generate'),
        btnStart: $('btn-start'),
        btnNext: $('btn-next'),
        btnReset: $('btn-reset'),
        btnBack1: $('btn-back-1'),
        step1: $('step1'),
        step2: $('step2'),
        step3: $('step3'),
        syllabusContent: $('syllabus-content'),
        syllabusMeta: $('syllabus-meta'),
        lessonContent: $('lesson-content'),
        lessonNumber: $('lesson-number'),
        errorBox: $('error-box'),
        errorText: $('error-text'),
        errorClose: $('error-close'),
    };

    // ===== 工具函数 =====

    function showError(msg) {
        el.errorText.textContent = msg;
        el.errorBox.style.display = 'flex';
        el.errorBox.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    function hideError() {
        el.errorBox.style.display = 'none';
    }

    function setLoading(btnEl, loading) {
        const text = btnEl.querySelector('.btn-text');
        const loader = btnEl.querySelector('.btn-loader');
        if (loading) {
            text.style.display = 'none';
            loader.style.display = 'inline-block';
            btnEl.disabled = true;
        } else {
            text.style.display = 'inline';
            loader.style.display = 'none';
            btnEl.disabled = false;
        }
    }

    function showStep(step) {
        [el.step1, el.step2, el.step3].forEach(s => s.style.display = 'none');
        step.style.display = 'block';
        step.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    function renderMarkdown(content) {
        if (typeof marked === 'undefined') {
            return `<div style="color:var(--red)">⚠️ Markdown 渲染库加载失败，请刷新页面重试</div><pre>${content}</pre>`;
        }
        const html = marked.parse(content, { breaks: true, gfm: true });
        // 代码高亮
        setTimeout(() => {
            if (typeof hljs !== 'undefined') {
                document.querySelectorAll('.markdown-body pre code').forEach(block => {
                    hljs.highlightElement(block);
                });
            }
        }, 50);
        return html;
    }

    // ===== API 调用 =====

    async function apiPost(url, data) {
        const resp = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        if (!resp.ok) {
            let detail = '';
            try { const j = await resp.json(); detail = j.detail || ''; } catch {}
            throw new Error(detail || `请求失败 (${resp.status})`);
        }
        return resp.json();
    }

    // ===== Step 1: 生成大纲 =====

    async function generateSyllabus() {
        if (state.busy) return;
        hideError();

        const topic = el.topic.value.trim();
        const level = el.level.value;
        if (!topic) { showError('请输入学习主题'); el.topic.focus(); return; }

        state.busy = true;
        setLoading(el.btnGenerate, true);

        try {
            const data = await apiPost('/api/syllabus', { topic, level });
            if (!data.syllabus) throw new Error('返回数据异常');

            state.topic = topic;
            state.level = level;
            state.syllabus = data.syllabus;
            state.currentLesson = 1;

            // 渲染大纲
            el.syllabusContent.innerHTML = renderMarkdown(data.syllabus);
            el.syllabusMeta.textContent = `📌 ${topic} · ${level === 'beginner' ? '入门' : level === 'intermediate' ? '进阶' : '高级'}`;

            showStep(el.step2);
        } catch (err) {
            showError('生成大纲失败：' + err.message);
        } finally {
            state.busy = false;
            setLoading(el.btnGenerate, false);
        }
    }

    // ===== Step 2 → 3: 开始教学 =====

    async function startLesson(lessonNum) {
        if (state.busy) return;
        hideError();

        state.busy = true;
        setLoading(el.btnStart, true);

        try {
            const data = await apiPost('/api/lesson', {
                topic: state.topic,
                level: state.level,
                syllabus: state.syllabus,
                lesson_number: lessonNum
            });
            if (!data.lesson) throw new Error('返回数据异常');

            el.lessonContent.innerHTML = renderMarkdown(data.lesson);
            el.lessonNumber.textContent = `第 ${lessonNum} 课`;
            state.currentLesson = lessonNum;

            showStep(el.step3);
        } catch (err) {
            showError('生成课程失败：' + err.message);
        } finally {
            state.busy = false;
            setLoading(el.btnStart, false);
        }
    }

    // ===== Step 3: 下一课 =====

    async function nextLesson() {
        if (state.busy) return;
        hideError();

        const nextNum = state.currentLesson + 1;
        state.busy = true;
        setLoading(el.btnNext, true);

        try {
            const data = await apiPost('/api/lesson', {
                topic: state.topic,
                level: state.level,
                syllabus: state.syllabus,
                lesson_number: nextNum
            });
            if (!data.lesson) throw new Error('返回数据异常');

            el.lessonContent.innerHTML = renderMarkdown(data.lesson);
            el.lessonNumber.textContent = `第 ${nextNum} 课`;
            state.currentLesson = nextNum;
        } catch (err) {
            showError('生成课程失败：' + err.message);
        } finally {
            state.busy = false;
            setLoading(el.btnNext, false);
        }
    }

    // ===== 重置 =====

    function reset() {
        state.topic = '';
        state.level = 'beginner';
        state.syllabus = '';
        state.currentLesson = 1;
        state.busy = false;
        el.topic.value = 'Python基础';
        el.level.value = 'beginner';
        hideError();
        showStep(el.step1);
    }

    // ===== 注册事件 =====

    el.btnGenerate.addEventListener('click', generateSyllabus);
    el.btnStart.addEventListener('click', () => startLesson(1));
    el.btnNext.addEventListener('click', nextLesson);
    el.btnReset.addEventListener('click', reset);
    el.btnBack1.addEventListener('click', reset);
    el.errorClose.addEventListener('click', hideError);

    el.topic.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') generateSyllabus();
    });

    // CDN 加载失败检测
    if (typeof marked === 'undefined') {
        console.warn('⚠️ marked.js 未加载，Markdown 渲染将降级');
    }
    if (typeof hljs === 'undefined') {
        console.warn('⚠️ highlight.js 未加载，代码高亮将降级');
    }

});
