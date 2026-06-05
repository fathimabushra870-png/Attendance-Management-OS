document.addEventListener('DOMContentLoaded', function () {
    const mobileMenuButton = document.getElementById('mobileMenuButton');
    const sidebar = document.querySelector('.sidebar');
    const topbarDate = document.getElementById('topbarDate');

    if (topbarDate) {
        const now = new Date();
        topbarDate.textContent = now.toLocaleDateString(undefined, {
            month: 'long',
            day: 'numeric',
            year: 'numeric'
        });
    }

    if (mobileMenuButton && sidebar) {
        // Toggle sidebar on hamburger button click
        mobileMenuButton.addEventListener('click', function () {
            if (window.innerWidth < 768) {
                sidebar.classList.remove('collapsed');
                sidebar.classList.toggle('expanded');
            } else {
                sidebar.classList.remove('expanded');
                sidebar.classList.toggle('collapsed');
            }
            // Toggle active state on button
            mobileMenuButton.classList.toggle('active');
        });

        // Close sidebar when clicking on a link (mobile)
        const sidebarLinks = sidebar.querySelectorAll('.sidebar-link');
        sidebarLinks.forEach(link => {
            link.addEventListener('click', function () {
                if (window.innerWidth < 900) {
                    sidebar.classList.remove('expanded');
                    mobileMenuButton.classList.remove('active');
                }
            });
        });

        // Close sidebar when clicking outside (mobile)
        document.addEventListener('click', function (event) {
            if (window.innerWidth < 900) {
                const isClickInsideSidebar = sidebar.contains(event.target);
                const isClickOnToggle = mobileMenuButton.contains(event.target);

                if (!isClickInsideSidebar && !isClickOnToggle && sidebar.classList.contains('expanded')) {
                    sidebar.classList.remove('expanded');
                    mobileMenuButton.classList.remove('active');
                }
            }
        });
    }

    const attendancePage = document.querySelector('.attendance-page');
    if (attendancePage) {
        const classSelect = document.getElementById('class_name');
        const sectionSelect = document.getElementById('section');
        const searchInput = document.getElementById('attendanceSearch');
        const bulkPresent = document.getElementById('markAllPresent');
        const bulkAbsent = document.getElementById('markAllAbsent');
        const attendanceForm = attendancePage.querySelector('.attendance-form');
        const unsavedBanner = attendancePage.querySelector('.unsaved-banner');
        const statusButtons = attendancePage.querySelectorAll('.status-pill');
        let unsavedChanges = false;

        function setReadOnlySectionState() {
            if (!classSelect || !sectionSelect) return;
            sectionSelect.disabled = !classSelect.value;
        }

        function setStatus(row, status) {
            const hiddenInput = row.querySelector('.attendance-status');
            const buttons = row.querySelectorAll('.status-pill');
            if (!hiddenInput) return;
            hiddenInput.value = status;
            buttons.forEach(button => {
                const active = button.dataset.status === status;
                button.classList.toggle('active', active);
                button.setAttribute('aria-pressed', active);
            });
        }

        function markAll(status) {
            attendancePage.querySelectorAll('.attendance-row').forEach(row => setStatus(row, status));
            markUnsaved();
        }

        function markUnsaved() {
            if (!unsavedBanner) return;
            unsavedChanges = true;
            unsavedBanner.hidden = false;
        }

        if (classSelect && sectionSelect) {
            classSelect.addEventListener('change', function () {
                setReadOnlySectionState();
            });
            setReadOnlySectionState();
        }

        statusButtons.forEach(button => {
            button.addEventListener('click', function () {
                if (button.disabled) return;
                const row = button.closest('tr');
                if (!row) return;
                setStatus(row, button.dataset.status);
                markUnsaved();
            });
        });

        if (searchInput) {
            searchInput.addEventListener('input', function () {
                const query = this.value.trim().toLowerCase();
                attendancePage.querySelectorAll('.attendance-row').forEach(row => {
                    const name = row.dataset.studentName || '';
                    const roll = row.dataset.studentRoll || '';
                    const visible = !query || name.includes(query) || roll.includes(query);
                    row.style.display = visible ? '' : 'none';
                });
            });
        }

        if (bulkPresent) {
            bulkPresent.addEventListener('click', function () {
                markAll('present');
            });
        }

        if (bulkAbsent) {
            bulkAbsent.addEventListener('click', function () {
                markAll('absent');
            });
        }

        attendancePage.querySelectorAll('.remarks-field').forEach(input => {
            input.addEventListener('input', markUnsaved);
        });

        if (attendanceForm) {
            attendanceForm.addEventListener('submit', function () {
                unsavedChanges = false;
            });
        }

        window.addEventListener('beforeunload', function (event) {
            if (unsavedChanges) {
                event.returnValue = '';
            }
        });
    }

    const recordsPage = document.querySelector('.attendance-records-page');
    if (recordsPage) {
        const downloadReportButton = document.getElementById('downloadReportButton');
        const reportMenu = document.getElementById('reportMenu');
        const exportCsvButton = document.getElementById('exportCsvButton');
        const exportPdfButton = document.getElementById('exportPdfButton');
        const selectAllRows = document.getElementById('selectAllRows');
        const rowCheckboxes = Array.from(document.querySelectorAll('.checkbox-row'));
        const bulkActionBar = document.getElementById('bulkActionBar');
        const bulkSelectionCount = document.getElementById('bulkSelectionCount');
        const exportSelected = document.getElementById('exportSelected');
        const changeStatusSelected = document.getElementById('changeStatusSelected');
        const clearSelection = document.getElementById('clearSelection');
        const clearFilters = document.getElementById('resetFilters');
        const clearFiltersFallback = document.getElementById('clearFiltersFallback');
        const perPageSelect = document.getElementById('perPageSelect');
        const paginationPrev = document.getElementById('paginationPrev');
        const paginationNext = document.getElementById('paginationNext');
        const paginationPills = document.getElementById('paginationPills');
        const filterForm = document.getElementById('filterForm');
        const selectedRangeInput = document.getElementById('selectedRange');
        const rangeChips = Array.from(document.querySelectorAll('.filter-chips .chip'));
        const classSelect = document.getElementById('class_name');
        const sectionSelect = document.getElementById('section');
        const studentInput = document.getElementById('student');
        const clearStudentSearch = document.getElementById('clearStudentSearch');
        const dateFromInput = document.getElementById('date_from');
        const dateToInput = document.getElementById('date_to');
        const drawerOverlay = document.getElementById('drawerOverlay');
        const viewDrawer = document.getElementById('viewDrawer');
        const editDrawer = document.getElementById('editDrawer');
        const closeViewDrawer = document.getElementById('closeViewDrawer');
        const closeEditDrawer = document.getElementById('closeEditDrawer');
        const cancelEdit = document.getElementById('cancelEdit');
        const editRecordForm = document.getElementById('editRecordForm');
        const editStatus = document.getElementById('editStatus');
        const editDate = document.getElementById('editDate');
        const editRemarks = document.getElementById('editRemarks');

        function updateBulkBar() {
            const selectedCount = rowCheckboxes.filter(checkbox => checkbox.checked).length;
            if (selectedCount > 0) {
                bulkActionBar.classList.remove('hidden');
                bulkSelectionCount.textContent = `${selectedCount} selected`;
            } else {
                bulkActionBar.classList.add('hidden');
            }
        }

        function updateReportMenuState() {
            if (!reportMenu) return;
            reportMenu.classList.toggle('hidden', true);
            downloadReportButton.setAttribute('aria-expanded', 'false');
        }

        function updateSectionState() {
            if (!classSelect || !sectionSelect) return;
            sectionSelect.disabled = !classSelect.value;
        }

        function setDateRange(range) {
            const now = new Date();
            let from = new Date(now);
            let to = new Date(now);
            if (range === 'today') {
                // already set
            } else if (range === 'week') {
                const weekday = now.getDay();
                const monday = new Date(now);
                monday.setDate(now.getDate() - (weekday === 0 ? 6 : weekday - 1));
                from = monday;
            } else if (range === 'month') {
                from = new Date(now.getFullYear(), now.getMonth(), 1);
            }
            const pad = value => String(value).padStart(2, '0');
            dateFromInput.value = `${from.getFullYear()}-${pad(from.getMonth() + 1)}-${pad(from.getDate())}`;
            dateToInput.value = `${to.getFullYear()}-${pad(to.getMonth() + 1)}-${pad(to.getDate())}`;
            selectedRangeInput.value = range;
            rangeChips.forEach(chip => chip.classList.toggle('active', chip.dataset.range === range));
        }

        if (downloadReportButton && reportMenu) {
            downloadReportButton.addEventListener('click', function (event) {
                event.stopPropagation();
                const isHidden = reportMenu.classList.contains('hidden');
                reportMenu.classList.toggle('hidden', !isHidden);
                downloadReportButton.setAttribute('aria-expanded', String(isHidden));
            });

            document.addEventListener('click', function (event) {
                if (!reportMenu.contains(event.target) && event.target !== downloadReportButton) {
                    reportMenu.classList.add('hidden');
                    downloadReportButton.setAttribute('aria-expanded', 'false');
                }
            });
        }

        if (exportCsvButton) {
            exportCsvButton.addEventListener('click', function () {
                exportTableToCSV('attendance-records.csv', 'attendanceTable');
                updateReportMenuState();
            });
        }

        if (exportPdfButton) {
            exportPdfButton.addEventListener('click', function () {
                window.print();
                updateReportMenuState();
            });
        }

        if (classSelect) {
            classSelect.addEventListener('change', updateSectionState);
            updateSectionState();
        }

        if (clearStudentSearch) {
            const toggleClearButton = () => {
                if (studentInput && studentInput.value.trim()) {
                    clearStudentSearch.classList.remove('hidden');
                } else {
                    clearStudentSearch.classList.add('hidden');
                }
            };
            studentInput.addEventListener('input', toggleClearButton);
            toggleClearButton();
            clearStudentSearch.addEventListener('click', function () {
                if (studentInput) {
                    studentInput.value = '';
                    studentInput.focus();
                    toggleClearButton();
                }
            });
        }

        rowCheckboxes.forEach(checkbox => {
            checkbox.addEventListener('change', updateBulkBar);
        });

        if (selectAllRows) {
            selectAllRows.addEventListener('change', function () {
                rowCheckboxes.forEach(checkbox => {
                    checkbox.checked = selectAllRows.checked;
                });
                updateBulkBar();
            });
        }

        if (exportSelected) {
            exportSelected.addEventListener('click', function () {
                const selectedRows = rowCheckboxes.filter(checkbox => checkbox.checked).map(checkbox => checkbox.closest('tr'));
                if (!selectedRows.length) {
                    return alert('Select records before exporting.');
                }
                const headers = ['Student', 'Roll #', 'Class', 'Section', 'Date', 'Status'];
                const csvRows = [headers.join(',')];
                selectedRows.forEach(row => {
                    const cells = row.querySelectorAll('td');
                    const rowData = [
                        row.dataset.studentName,
                        row.dataset.rollNumber,
                        row.dataset.class,
                        row.dataset.section,
                        row.dataset.date,
                        row.dataset.status
                    ];
                    csvRows.push(rowData.map(value => `"${value}"`).join(','));
                });
                const csvContent = csvRows.join('\n');
                const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
                const link = document.createElement('a');
                link.href = URL.createObjectURL(blob);
                link.download = 'attendance-selected.csv';
                link.click();
            });
        }

        if (changeStatusSelected) {
            changeStatusSelected.addEventListener('click', function () {
                const newStatus = window.prompt('Enter status for selected records (present, absent, late, leave):', 'present');
                if (!newStatus) return;
                const normalized = newStatus.trim().toLowerCase();
                const valid = ['present', 'absent', 'late', 'leave'];
                if (!valid.includes(normalized)) {
                    return alert('Status must be present, absent, late, or leave.');
                }
                rowCheckboxes.filter(checkbox => checkbox.checked).forEach(checkbox => {
                    const row = checkbox.closest('tr');
                    if (!row) return;
                    row.dataset.status = normalized;
                    const badge = row.querySelector('.status-pill');
                    if (badge) {
                        badge.textContent = normalized.charAt(0).toUpperCase() + normalized.slice(1);
                        badge.className = `status-pill status-${normalized}`;
                    }
                });
            });
        }

        if (clearSelection) {
            clearSelection.addEventListener('click', function () {
                rowCheckboxes.forEach(checkbox => (checkbox.checked = false));
                if (selectAllRows) {
                    selectAllRows.checked = false;
                }
                updateBulkBar();
            });
        }

        if (clearFilters) {
            clearFilters.addEventListener('click', function () {
                window.location.href = window.location.pathname;
            });
        }

        if (clearFiltersFallback) {
            clearFiltersFallback.addEventListener('click', function () {
                window.location.href = window.location.pathname;
            });
        }

        if (perPageSelect) {
            perPageSelect.addEventListener('change', function () {
                const params = new URLSearchParams(window.location.search);
                params.set('per_page', this.value);
                params.set('page', '1');
                window.location.search = params.toString();
            });
        }

        function updatePage(pageNumber) {
            const params = new URLSearchParams(window.location.search);
            params.set('page', pageNumber);
            window.location.search = params.toString();
        }

        if (paginationPrev) {
            paginationPrev.addEventListener('click', function () {
                const currentPage = Number(new URLSearchParams(window.location.search).get('page') || '1');
                updatePage(currentPage - 1);
            });
        }

        if (paginationNext) {
            paginationNext.addEventListener('click', function () {
                const currentPage = Number(new URLSearchParams(window.location.search).get('page') || '1');
                updatePage(currentPage + 1);
            });
        }

        if (paginationPills) {
            paginationPills.addEventListener('click', function (event) {
                const button = event.target.closest('.pagination-pill');
                if (button) {
                    updatePage(button.dataset.page);
                }
            });
        }

        rangeChips.forEach(chip => {
            chip.addEventListener('click', function () {
                setDateRange(this.dataset.range);
                selectedRangeInput.value = this.dataset.range;
            });
        });

        const actionButtons = Array.from(document.querySelectorAll('.action-view, .action-edit'));

        function openDrawer(drawer) {
            drawerOverlay.classList.remove('hidden');
            drawer.classList.remove('hidden');
            drawer.focus();
        }

        function closeDrawers() {
            drawerOverlay.classList.add('hidden');
            viewDrawer.classList.add('hidden');
            editDrawer.classList.add('hidden');
        }

        function setDrawerValues(record) {
            const studentName = record.dataset.studentName;
            const rollNumber = record.dataset.rollNumber;
            const className = record.dataset.class;
            const sectionName = record.dataset.section;
            const recordDate = record.dataset.date;
            const status = record.dataset.status;
            const remarks = record.dataset.remarks || '-';
            const markedBy = record.dataset.markedBy;
            const timestamp = record.dataset.timestamp;
            const initials = studentName.split(' ').map(part => part[0]).slice(0, 2).join('').toUpperCase();

            document.getElementById('drawerAvatar').textContent = initials;
            document.getElementById('drawerStudentName').textContent = studentName;
            document.getElementById('drawerStudentRoll').textContent = `Roll ${rollNumber}`;
            document.getElementById('drawerClass').textContent = className;
            document.getElementById('drawerSection').textContent = sectionName;
            document.getElementById('drawerDate').textContent = recordDate;
            document.getElementById('drawerTime').textContent = timestamp.split(' ')[1] || '';
            document.getElementById('drawerStatus').innerHTML = `<span class="status-pill status-${status}">${status.charAt(0).toUpperCase() + status.slice(1)}</span>`;
            document.getElementById('drawerModified').textContent = `${markedBy} · ${timestamp}`;
            document.getElementById('drawerRemarks').textContent = remarks;

            document.getElementById('editDrawerAvatar').textContent = initials;
            document.getElementById('editDrawerStudentName').textContent = studentName;
            document.getElementById('editDrawerStudentRoll').textContent = `Roll ${rollNumber}`;
            editStatus.value = status;
            editDate.value = recordDate;
            editRemarks.value = record.dataset.remarks;
            editRecordForm.action = `/edit-attendance/${record.dataset.recordId}`;
        }

        actionButtons.forEach(button => {
            button.addEventListener('click', function () {
                const row = this.closest('tr');
                if (!row) return;
                setDrawerValues(row);
                if (this.classList.contains('action-view')) {
                    openDrawer(viewDrawer);
                } else {
                    openDrawer(editDrawer);
                }
            });
        });

        if (drawerOverlay) {
            drawerOverlay.addEventListener('click', closeDrawers);
        }
        if (closeViewDrawer) {
            closeViewDrawer.addEventListener('click', closeDrawers);
        }
        if (closeEditDrawer) {
            closeEditDrawer.addEventListener('click', closeDrawers);
        }
        if (cancelEdit) {
            cancelEdit.addEventListener('click', closeDrawers);
        }

        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape') {
                closeDrawers();
            }
        });
    }

    const reportsPage = document.querySelector('.reports-page');
    if (reportsPage) {
        const filterForm = document.getElementById('reportsFilterForm');
        const rangeInput = document.getElementById('selectedRange');
        const monthPicker = document.getElementById('monthPicker');
        const quickChips = Array.from(document.querySelectorAll('.quick-select-chip'));
        const filterPillButtons = Array.from(document.querySelectorAll('.filter-pill-remove'));
        const toolbarSearch = document.getElementById('toolbarStudentSearch');
        const studentFilterInput = document.getElementById('studentFilterInput');
        const atRiskToggle = document.getElementById('atRiskOnlyToggle');
        const downloadPdfButton = document.getElementById('downloadPdfButton');
        const reportToolbar = document.querySelector('.report-toolbar');
        const tableBody = document.querySelector('#reportsTable tbody');
        const paginationPills = document.getElementById('paginationPills');
        const prevPageButton = document.querySelector('.pagination-btn[data-action="prev"]');
        const nextPageButton = document.querySelector('.pagination-btn[data-action="next"]');
        const reportRows = Array.from(document.querySelectorAll('.view-profile-button'));
        const atRiskCard = document.querySelector('.kpi-card[data-action="at-risk-filter"]');
        const studentDrawer = document.getElementById('studentDrawer');
        const drawerOverlay = document.getElementById('reportsDrawerOverlay');
        const closeStudentDrawer = document.getElementById('closeStudentDrawer');
        const drawerAvatar = document.getElementById('drawerAvatar');
        const drawerStudentName = document.getElementById('studentDrawerName');
        const drawerStudentTag = document.getElementById('drawerStudentTag');
        const drawerPresentCount = document.getElementById('drawerPresentCount');
        const drawerAbsentCount = document.getElementById('drawerAbsentCount');
        const drawerLateCount = document.getElementById('drawerLateCount');
        const drawerLeaveCount = document.getElementById('drawerLeaveCount');
        const drawerCalendar = document.getElementById('drawerCalendar');
        const studentSparklineChartCanvas = document.getElementById('studentSparklineChart');
        const markAttendanceShortcut = document.getElementById('markAttendanceShortcut');
        let studentSparklineChart = null;

        function setRange(range) {
            if (!rangeInput) return;
            rangeInput.value = range;
            if (range !== 'custom' && monthPicker) {
                monthPicker.value = '';
            }
        }

        quickChips.forEach(chip => {
            chip.addEventListener('click', function () {
                setRange(this.dataset.range);
                filterForm.submit();
            });
        });

        if (monthPicker) {
            monthPicker.addEventListener('input', function () {
                if (this.value) {
                    setRange('custom');
                }
            });
        }

        filterPillButtons.forEach(button => {
            button.addEventListener('click', function () {
                const params = new URLSearchParams(window.location.search);
                const param = this.dataset.param;
                params.delete(param);
                if (param === 'range') {
                    params.delete('month');
                }
                window.location.search = params.toString();
            });
        });

        if (toolbarSearch && studentFilterInput) {
            toolbarSearch.addEventListener('keypress', function (event) {
                if (event.key === 'Enter') {
                    event.preventDefault();
                    studentFilterInput.value = this.value.trim();
                    filterForm.submit();
                }
            });
        }

        if (atRiskToggle) {
            atRiskToggle.addEventListener('change', function () {
                filterForm.submit();
            });
        }

        if (atRiskCard) {
            atRiskCard.addEventListener('click', function () {
                if (atRiskToggle) {
                    atRiskToggle.checked = true;
                }
                filterForm.submit();
            });
            atRiskCard.addEventListener('keypress', function (event) {
                if (event.key === 'Enter' || event.key === ' ') {
                    event.preventDefault();
                    if (atRiskToggle) {
                        atRiskToggle.checked = true;
                    }
                    filterForm.submit();
                }
            });
        }

        if (downloadPdfButton) {
            downloadPdfButton.addEventListener('click', function () {
                window.print();
            });
        }

        const trendCanvas = document.getElementById('monthlyTrendChart');
        const distributionCanvas = document.getElementById('attendanceDistributionChart');

        if (window.reportData && trendCanvas && typeof Chart !== 'undefined') {
            const ctx = trendCanvas.getContext('2d');
            new Chart(ctx, {
                type: 'line',
                data: {
                    labels: window.reportData.labels,
                    datasets: [
                        {
                            label: 'Present %',
                            data: window.reportData.present,
                            borderColor: '#2D6BE4',
                            backgroundColor: 'rgba(45, 107, 228, 0.18)',
                            fill: true,
                            tension: 0.35,
                            pointRadius: 4,
                            pointBackgroundColor: '#2D6BE4',
                            borderWidth: 3,
                        },
                        {
                            label: 'Absent %',
                            data: window.reportData.absent,
                            borderColor: '#DC2626',
                            backgroundColor: 'rgba(220, 38, 38, 0.14)',
                            fill: true,
                            tension: 0.35,
                            pointRadius: 4,
                            pointBackgroundColor: '#DC2626',
                            borderWidth: 3,
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'top', labels: { color: '#475569' } },
                        tooltip: {
                            callbacks: {
                                label: function (context) {
                                    return context.dataset.label + ': ' + context.parsed.y + '%';
                                }
                            }
                        }
                    },
                    scales: {
                        x: {
                            grid: { display: false },
                            ticks: { color: '#64748B' }
                        },
                        y: {
                            beginAtZero: true,
                            max: 100,
                            ticks: {
                                color: '#64748B',
                                callback: function (value) { return value + '%'; }
                            },
                            grid: {
                                color: 'rgba(15, 23, 42, 0.08)',
                                drawBorder: false
                            }
                        }
                    }
                }
            });
        }

        if (window.reportData && distributionCanvas && typeof Chart !== 'undefined') {
            const ctx = distributionCanvas.getContext('2d');
            new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: ['Present', 'Absent', 'Late', 'Leave'],
                    datasets: [{
                        data: window.reportData.donut,
                        backgroundColor: ['#16A34A', '#DC2626', '#F59E0B', '#D97706'],
                        borderWidth: 0,
                        cutout: '70%'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            callbacks: {
                                label: function (context) {
                                    return context.label + ': ' + context.parsed;
                                }
                            }
                        }
                    }
                }
            });
        }

        function renderCalendar(history) {
            if (!drawerCalendar) return;
            drawerCalendar.innerHTML = '';
            history.forEach((status, index) => {
                const dot = document.createElement('div');
                dot.className = `calendar-dot ${status}`;
                dot.textContent = index + 1;
                drawerCalendar.appendChild(dot);
            });
        }

        function renderStudentSparkline(values) {
            if (!studentSparklineChartCanvas || typeof Chart === 'undefined') return;
            if (studentSparklineChart) {
                studentSparklineChart.destroy();
            }
            const ctx = studentSparklineChartCanvas.getContext('2d');
            studentSparklineChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: values.map((value, index) => index + 1),
                    datasets: [{
                        label: 'Attendance %',
                        data: values,
                        borderColor: '#2D6BE4',
                        backgroundColor: 'rgba(45, 107, 228, 0.18)',
                        fill: true,
                        pointRadius: 0,
                        borderWidth: 2,
                        tension: 0.35,
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false },
                        tooltip: { enabled: false }
                    },
                    scales: {
                        x: { display: false },
                        y: {
                            display: true,
                            beginAtZero: true,
                            max: 100,
                            ticks: { color: '#64748B', callback: value => `${value}%` },
                            grid: { color: 'rgba(15, 23, 42, 0.08)' }
                        }
                    }
                }
            });
        }

        function openStudentDrawer(row) {
            if (!row) return;
            const title = row.dataset.studentName;
            const className = row.dataset.class;
            const sectionName = row.dataset.section;
            const present = row.dataset.present;
            const absent = row.dataset.absent;
            const late = row.dataset.late;
            const leave = row.dataset.leave;
            const history = JSON.parse(row.dataset.history || '[]');
            const sparkline = JSON.parse(row.dataset.sparkline || '[]');
            const initials = title.split(' ').map(part => part[0]).slice(0, 2).join('').toUpperCase();

            if (drawerAvatar) {
                drawerAvatar.textContent = initials;
            }
            if (drawerStudentName) {
                drawerStudentName.textContent = title;
            }
            if (drawerStudentTag) {
                drawerStudentTag.textContent = `Class ${className} · Section ${sectionName}`;
            }
            if (drawerPresentCount) {
                drawerPresentCount.textContent = present;
            }
            if (drawerAbsentCount) {
                drawerAbsentCount.textContent = absent;
            }
            if (drawerLateCount) {
                drawerLateCount.textContent = late;
            }
            if (drawerLeaveCount) {
                drawerLeaveCount.textContent = leave;
            }
            if (markAttendanceShortcut) {
                const url = new URL(markAttendanceShortcut.href, window.location.origin);
                url.searchParams.set('class', className);
                url.searchParams.set('section', sectionName);
                markAttendanceShortcut.href = url.toString();
            }
            renderCalendar(history);
            renderStudentSparkline(sparkline);
            if (drawerOverlay) drawerOverlay.classList.remove('hidden');
            if (studentDrawer) studentDrawer.classList.remove('hidden');
        }

        if (reportRows) {
            reportRows.forEach(button => {
                button.addEventListener('click', function () {
                    const row = this.closest('tr');
                    openStudentDrawer(row);
                });
            });
        }

        if (drawerOverlay) {
            drawerOverlay.addEventListener('click', function () {
                drawerOverlay.classList.add('hidden');
                studentDrawer.classList.add('hidden');
            });
        }

        if (closeStudentDrawer) {
            closeStudentDrawer.addEventListener('click', function () {
                drawerOverlay.classList.add('hidden');
                studentDrawer.classList.add('hidden');
            });
        }

        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape' && studentDrawer && !studentDrawer.classList.contains('hidden')) {
                drawerOverlay.classList.add('hidden');
                studentDrawer.classList.add('hidden');
            }
        });

        if (prevPageButton) {
            prevPageButton.addEventListener('click', function () {
                const params = new URLSearchParams(window.location.search);
                const currentPage = Number(params.get('page') || '1');
                if (currentPage > 1) {
                    params.set('page', currentPage - 1);
                    window.location.search = params.toString();
                }
            });
        }

        if (nextPageButton) {
            nextPageButton.addEventListener('click', function () {
                const params = new URLSearchParams(window.location.search);
                const currentPage = Number(params.get('page') || '1');
                params.set('page', currentPage + 1);
                window.location.search = params.toString();
            });
        }

        if (paginationPills) {
            paginationPills.addEventListener('click', function (event) {
                const button = event.target.closest('.pagination-pill');
                if (!button) return;
                const params = new URLSearchParams(window.location.search);
                params.set('page', button.dataset.page);
                window.location.search = params.toString();
            });
        }
    }

    function exportTableToCSV(filename, tableId) {
        const table = document.getElementById(tableId);
        if (!table) return;
        const rows = Array.from(table.querySelectorAll('thead tr, tbody tr'));
        const csv = rows.map(row => {
            const cells = Array.from(row.querySelectorAll('th, td'));
            return cells.map(cell => `"${cell.innerText.replace(/\"/g, '""').trim()}"`).join(',');
        }).join('\n');
        const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
        const link = document.createElement('a');
        link.href = URL.createObjectURL(blob);
        link.setAttribute('download', filename);
        link.click();
    }

    document.querySelectorAll('.confirm-delete').forEach(function (button) {
        button.addEventListener('click', function (event) {
            if (!confirm('Are you sure you want to delete this record?')) {
                event.preventDefault();
            }
        });
    });

    const dashboardData = window.dashboardData || {
        overviewLabels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'],
        overviewValues: [74, 82, 78, 88, 85, 92],
        attendancePercentage: 86.88,
        classBreakdown: [
            { label: 'Class 10-A', value: 92, color: '#4361ee' },
            { label: 'Class 10-B', value: 88, color: '#2ec4b6' },
            { label: 'Class 9-A', value: 85, color: '#f4a261' },
            { label: 'Class 9-B', value: 82, color: '#e63946' },
            { label: 'Class 8-A', value: 80, color: '#7c3aed' }
        ]
    };

    const overviewCanvas = document.getElementById('attendanceOverviewChart');
    if (overviewCanvas && typeof Chart !== 'undefined') {
        const ctx = overviewCanvas.getContext('2d');
        const gradient = ctx.createLinearGradient(0, 0, 0, overviewCanvas.height);
        gradient.addColorStop(0, 'rgba(67, 97, 238, 0.35)');
        gradient.addColorStop(1, 'rgba(67, 97, 238, 0.05)');

        new Chart(ctx, {
            type: 'line',
            data: {
                labels: dashboardData.overviewLabels,
                datasets: [{
                    label: 'Attendance %',
                    data: dashboardData.overviewValues,
                    backgroundColor: gradient,
                    borderColor: '#4361ee',
                    pointBackgroundColor: '#1d4ed8',
                    pointBorderColor: '#fff',
                    pointRadius: 5,
                    fill: true,
                    tension: 0.4,
                    borderWidth: 3,
                    pointHoverRadius: 7,
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    x: {
                        grid: { display: false },
                        ticks: { color: '#6c757d' }
                    },
                    y: {
                        beginAtZero: true,
                        max: 100,
                        ticks: {
                            color: '#6c757d',
                            callback: function(value) { return value + '%'; }
                        },
                        grid: {
                            color: 'rgba(16, 42, 67, 0.08)',
                            drawBorder: false
                        }
                    }
                }
            }
        });
    }

    const donutCanvas = document.getElementById('attendanceByClassChart');
    if (donutCanvas && typeof Chart !== 'undefined') {
        const donutCtx = donutCanvas.getContext('2d');
        new Chart(donutCtx, {
            type: 'doughnut',
            data: {
                labels: dashboardData.classBreakdown.map(item => item.label),
                datasets: [{
                    data: dashboardData.classBreakdown.map(item => item.value),
                    backgroundColor: dashboardData.classBreakdown.map(item => item.color),
                    cutout: '70%'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return context.label + ': ' + context.parsed + '%';
                            }
                        }
                    }
                }
            }
        });
    }

    document.querySelectorAll('.confirm-delete').forEach(function (button) {
        button.addEventListener('click', function (event) {
            if (!confirm('Are you sure you want to delete this record?')) {
                event.preventDefault();
            }
        });
    });
});
