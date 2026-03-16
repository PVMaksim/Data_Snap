/**
 * Video Summary Bot — Frontend Application
 */

// State
let currentTaskId = null;
let pollInterval = null;
let taskData = null;

// =============================================================================
// Tab Switching
// =============================================================================

function switchTab(tab) {
    const youtubeForm = document.getElementById('youtube-form');
    const uploadForm = document.getElementById('upload-form');
    const youtubeTab = document.getElementById('tab-youtube');
    const uploadTab = document.getElementById('tab-upload');

    if (tab === 'youtube') {
        youtubeForm.classList.remove('hidden');
        uploadForm.classList.add('hidden');
        youtubeTab.classList.add('bg-blue-100', 'text-blue-700');
        youtubeTab.classList.remove('text-gray-600');
        uploadTab.classList.remove('bg-blue-100', 'text-blue-700');
        uploadTab.classList.add('text-gray-600');
    } else {
        uploadForm.classList.remove('hidden');
        youtubeForm.classList.add('hidden');
        uploadTab.classList.add('bg-blue-100', 'text-blue-700');
        uploadTab.classList.remove('text-gray-600');
        youtubeTab.classList.remove('bg-blue-100', 'text-blue-700');
        youtubeTab.classList.add('text-gray-600');
    }
}

// =============================================================================
// Form Submission
// =============================================================================

// YouTube Form
document.getElementById('youtube-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const url = document.getElementById('youtube-url').value;
    const mode = document.getElementById('mode-youtube').value;

    await createTask({
        source: url,
        source_type: 'youtube',
        summary_mode: mode,
    });
});

// Upload Form
document.getElementById('upload-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const fileInput = document.getElementById('video-file');
    const file = fileInput.files[0];
    const mode = document.getElementById('mode-upload').value;

    if (!file) {
        alert('Пожалуйста, выберите файл');
        return;
    }

    // Validate file size (500 MB)
    const maxSize = 500 * 1024 * 1024;
    if (file.size > maxSize) {
        alert('Размер файла не должен превышать 500 МБ');
        return;
    }

    // Create FormData for file upload
    const formData = new FormData();
    formData.append('source', 'upload');
    formData.append('source_type', 'local');
    formData.append('summary_mode', mode);
    formData.append('file', file);

    await createTask(formData, true);
});

// =============================================================================
// API Calls
// =============================================================================

async function createTask(data, isFormData = false) {
    const statusContainer = document.getElementById('status-container');
    const resultContainer = document.getElementById('result-container');
    const errorContainer = document.getElementById('error-container');

    // Reset UI
    statusContainer.classList.remove('hidden');
    resultContainer.classList.add('hidden');
    errorContainer.classList.add('hidden');

    try {
        const response = await fetch('/api/tasks', {
            method: 'POST',
            body: data,
            // Don't set Content-Type header for FormData (browser sets it automatically)
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка создания задачи');
        }

        const result = await response.json();
        currentTaskId = result.task_id;

        document.getElementById('task-id').textContent = currentTaskId;
        updateStatusText('pending');

        // Start polling
        startPolling();

    } catch (error) {
        showError(error.message);
        statusContainer.classList.add('hidden');
    }
}

// =============================================================================
// Polling
// =============================================================================

function startPolling() {
    if (pollInterval) {
        clearInterval(pollInterval);
    }

    pollInterval = setInterval(async () => {
        if (!currentTaskId) return;

        try {
            const response = await fetch(`/api/tasks/${currentTaskId}`);
            if (!response.ok) throw new Error('Ошибка получения статуса');

            const task = await response.json();
            taskData = task;

            updateStatusText(task.status);

            if (task.status === 'completed') {
                showResult(task);
                stopPolling();
            } else if (task.status === 'failed') {
                showError(task.error_message || 'Обработка не удалась');
                stopPolling();
            }

        } catch (error) {
            console.error('Polling error:', error);
        }
    }, 2000); // Poll every 2 seconds
}

function stopPolling() {
    if (pollInterval) {
        clearInterval(pollInterval);
        pollInterval = null;
    }
}

// =============================================================================
// UI Updates
// =============================================================================

function updateStatusText(status) {
    const statusText = document.getElementById('status-text');
    const statusMessages = {
        'pending': 'Ожидание обработки...',
        'processing': 'Загрузка видео...',
        'transcribing': 'Транскрипция аудио...',
        'summarizing': 'Генерация пересказа...',
        'completed': 'Обработка завершена!',
        'failed': 'Ошибка обработки',
    };
    statusText.textContent = statusMessages[status] || status;
}

function showResult(task) {
    const statusContainer = document.getElementById('status-container');
    const resultContainer = document.getElementById('result-container');

    statusContainer.classList.add('hidden');
    resultContainer.classList.remove('hidden');

    document.getElementById('detected-language').textContent =
        task.detected_language || 'Не определён';

    // Show short summary by default
    showSummary('short');
}

function showSummary(type) {
    if (!taskData) return;

    // Update tabs
    ['short', 'detailed', 'keypoints'].forEach(t => {
        const tab = document.getElementById(`summary-${t}-tab`);
        if (t === type) {
            tab.classList.add('text-blue-600', 'border-b-2', 'border-blue-600');
            tab.classList.remove('text-gray-600');
        } else {
            tab.classList.remove('text-blue-600', 'border-b-2', 'border-blue-600');
            tab.classList.add('text-gray-600');
        }
    });

    // Update content
    const contentDiv = document.getElementById('summary-content');
    let content = '';

    if (type === 'short') {
        content = taskData.summary || 'Нет данных';
    } else if (type === 'detailed') {
        content = taskData.summary_detailed || taskData.summary || 'Нет данных';
    } else if (type === 'keypoints') {
        content = taskData.summary_key_points || taskData.summary || 'Нет данных';
    }

    contentDiv.querySelector('p').textContent = content;
}

function showError(message) {
    const errorContainer = document.getElementById('error-container');
    const errorMessage = document.getElementById('error-message');

    errorContainer.classList.remove('hidden');
    errorMessage.textContent = message;
}

function copyResult() {
    if (!taskData) return;

    const content = document.getElementById('summary-content').querySelector('p').textContent;
    navigator.clipboard.writeText(content).then(() => {
        alert('Скопировано в буфер обмена!');
    }).catch(err => {
        console.error('Failed to copy:', err);
    });
}

// =============================================================================
// History
// =============================================================================

async function loadHistory() {
    try {
        const response = await fetch('/api/tasks?page=1&page_size=10');
        if (!response.ok) throw new Error('Ошибка загрузки истории');

        const data = await response.json();
        renderHistory(data.tasks);

    } catch (error) {
        console.error('History load error:', error);
        document.getElementById('history-list').innerHTML =
            '<p class="text-red-500 text-sm">Ошибка загрузки истории</p>';
    }
}

function renderHistory(tasks) {
    const historyList = document.getElementById('history-list');

    if (tasks.length === 0) {
        historyList.innerHTML = '<p class="text-gray-500 text-sm">История пуста</p>';
        return;
    }

    const statusColors = {
        'pending': 'bg-yellow-500',
        'processing': 'bg-blue-500',
        'transcribing': 'bg-purple-500',
        'summarizing': 'bg-pink-500',
        'completed': 'bg-green-500',
        'failed': 'bg-red-500',
    };

    const statusLabels = {
        'pending': 'Ожидание',
        'processing': 'Обработка',
        'transcribing': 'Транскрипция',
        'summarizing': 'Пересказ',
        'completed': 'Готово',
        'failed': 'Ошибка',
    };

    historyList.innerHTML = tasks.map(task => `
        <div class="flex items-center justify-between p-3 bg-gray-50 rounded-lg hover:bg-gray-100 cursor-pointer"
             onclick="showTaskDetails('${task.task_id}')">
            <div class="flex items-center gap-3">
                <span class="status-${task.status} w-3 h-3 rounded-full"></span>
                <span class="text-sm font-medium text-gray-900">
                    ${task.source_type === 'youtube' ? '📺 YouTube' : '📁 Файл'}
                </span>
                <span class="text-xs text-gray-500">
                    ${new Date(task.created_at).toLocaleString('ru-RU')}
                </span>
            </div>
            <span class="text-xs px-2 py-1 rounded ${statusColors[task.status]} text-white">
                ${statusLabels[task.status]}
            </span>
        </div>
    `).join('');
}

function showTaskDetails(taskId) {
    currentTaskId = taskId;
    startPolling();

    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });

    // Show status container
    const statusContainer = document.getElementById('status-container');
    statusContainer.classList.remove('hidden');
    document.getElementById('result-container').classList.add('hidden');
    document.getElementById('error-container').classList.add('hidden');
}

// =============================================================================
// Initialize
// =============================================================================

document.addEventListener('DOMContentLoaded', () => {
    loadHistory();
});
