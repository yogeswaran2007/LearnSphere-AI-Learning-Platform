
import React, { useCallback, useEffect, useMemo, useState } from 'react'
import './Dashboard.css'

const API_URL = 'https://learnsphere-ai-learning-platform-2.onrender.com'
const GOAL_KEY = 'learnsphere_weekly_goal'
const RECENT_KEY = 'learnsphere_recent_course'
const EMPTY_COURSES = []

const getToken = () => localStorage.getItem('access_token')

const getHeaders = () => {
  const token = getToken()
  if (!token) throw new Error('Please login again to view your dashboard.')

  return {
    Authorization: `Bearer ${token}`,
    'Content-Type': 'application/json'
  }
}

const getError = (data, fallback) => {
  if (typeof data?.detail === 'string') return data.detail
  if (Array.isArray(data?.detail)) {
    return data.detail.map((item) => item.msg).join(', ')
  }
  return data?.message || fallback
}

const safeJson = async (response) => {
  try {
    return await response.json()
  } catch {
    return {}
  }
}

const getCourseId = (course) => Number(course?.course_id || course?.id)

function Dashboard({
  user,
  courses: incomingCourses = EMPTY_COURSES,
  onOpenCourse,
  onLogout,
  onExplore
}) {
  const isInstructor = user?.role === 'instructor'

  const [courses, setCourses] = useState(incomingCourses)
  const [courseProgress, setCourseProgress] = useState([])
  const [certificates, setCertificates] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState('All')
  const [goal, setGoal] = useState(() => {
    const saved = Number(localStorage.getItem(GOAL_KEY))
    return saved > 0 ? saved : 5
  })
  const [goalInput, setGoalInput] = useState('')
  const [goalMessage, setGoalMessage] = useState('')
  const [downloading, setDownloading] = useState('')
  const [activeTab, setActiveTab] = useState('overview')

  const loadDashboard = useCallback(async () => {
    if (!user || isInstructor) {
      setLoading(false)
      return
    }

    setLoading(true)
    setError('')

    try {
      let courseList = Array.isArray(incomingCourses) ? incomingCourses : []

      if (courseList.length === 0) {
        const response = await fetch(`${API_URL}/api/courses`)
        const data = await safeJson(response)

        if (!response.ok) {
          throw new Error(getError(data, 'Unable to load courses.'))
        }

        courseList = Array.isArray(data.courses) ? data.courses : []
      }

      setCourses(courseList)

      const progressResults = await Promise.all(
        courseList.map(async (course) => {
          const courseId = getCourseId(course)

          if (!courseId) return null

          try {
            const response = await fetch(
              `${API_URL}/api/courses/${courseId}/lessons`,
              { headers: getHeaders() }
            )

            if (!response.ok) return null

            const data = await safeJson(response)
            const lessons = Array.isArray(data.lessons) ? data.lessons : []

            if (!lessons.length) return null

            const completed = lessons.filter(
              (lesson) => Boolean(lesson.is_completed)
            ).length

            const certificateResponse = await fetch(
              `${API_URL}/api/courses/${courseId}/certificate`,
              { headers: getHeaders() }
            )

            let certificate = null

            if (certificateResponse.ok) {
              const certificateData = await safeJson(certificateResponse)
              certificate = certificateData.certificate || null
            }

            return {
              courseId,
              course,
              lessons,
              totalLessons: lessons.length,
              completedLessons: completed,
              percentage: Math.round((completed / lessons.length) * 100),
              certificate
            }
          } catch (requestError) {
            console.warn(
              `Unable to load progress for course ${courseId}:`,
              requestError
            )
            return null
          }
        })
      )

      const enrolled = progressResults
        .filter(Boolean)
        .sort((a, b) => b.courseId - a.courseId)

      setCourseProgress(enrolled)

      setCertificates(
        enrolled
          .filter((item) => item.certificate?.certificate_code)
          .map((item) => ({
            ...item.certificate,
            courseId: item.courseId,
            courseTitle: item.course.title
          }))
      )
    } catch (loadError) {
      console.error('Dashboard loading error:', loadError)
      setError(loadError.message || 'Unable to load dashboard.')
    } finally {
      setLoading(false)
    }
  }, [user, isInstructor, incomingCourses])

  useEffect(() => {
    setCourses(incomingCourses)
  }, [incomingCourses])

  useEffect(() => {
    loadDashboard()
  }, [loadDashboard])

  const enrolledIds = useMemo(
    () => new Set(courseProgress.map((item) => item.courseId)),
    [courseProgress]
  )

  const completedCourses = useMemo(
    () => courseProgress.filter((item) => item.percentage === 100),
    [courseProgress]
  )

  const totalCompletedLessons = useMemo(
    () => courseProgress.reduce(
      (total, item) => total + item.completedLessons,
      0
    ),
    [courseProgress]
  )

  const totalLessons = useMemo(
    () => courseProgress.reduce(
      (total, item) => total + item.totalLessons,
      0
    ),
    [courseProgress]
  )

  const overallProgress = totalLessons
    ? Math.round((totalCompletedLessons / totalLessons) * 100)
    : 0

  const recentCourse = useMemo(() => {
    const recentId = Number(localStorage.getItem(RECENT_KEY))
    return (
      courseProgress.find((item) => item.courseId === recentId) ||
      courseProgress.find((item) => item.percentage < 100) ||
      courseProgress[0] ||
      null
    )
  }, [courseProgress])

  const filteredCourses = useMemo(() => {
    const query = search.trim().toLowerCase()

    return courses.filter((course) => {
      const courseId = getCourseId(course)
      const enrolled = enrolledIds.has(courseId)

      const matchesFilter =
        filter === 'All' ||
        (filter === 'Enrolled' && enrolled) ||
        (filter === 'Not Started' && !enrolled)

      const matchesSearch = [
        course.title,
        course.category,
        course.description,
        course.level
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase()
        .includes(query)

      return matchesFilter && matchesSearch
    })
  }, [courses, enrolledIds, filter, search])

  const openCourse = (course) => {
    const courseId = getCourseId(course)
    if (courseId) {
      localStorage.setItem(RECENT_KEY, String(courseId))
    }

    if (typeof onOpenCourse === 'function') {
      onOpenCourse(course)
    } else {
      setError('Course opening is not connected. Please connect onOpenCourse in App.jsx.')
    }
  }

  const downloadCertificate = async (certificate) => {
    const code = certificate.certificate_code

    if (!code) return

    setDownloading(code)
    setError('')

    try {
      const response = await fetch(
        `${API_URL}/api/certificates/${encodeURIComponent(code)}/download`,
        { headers: getHeaders() }
      )

      if (!response.ok) {
        const data = await safeJson(response)
        throw new Error(getError(data, 'Unable to download certificate.'))
      }

      const blob = await response.blob()
      const fileUrl = window.URL.createObjectURL(blob)
      const link = document.createElement('a')

      link.href = fileUrl
      link.download = `LearnSphere-${code}.pdf`
      document.body.appendChild(link)
      link.click()
      link.remove()

      window.URL.revokeObjectURL(fileUrl)
    } catch (downloadError) {
      setError(downloadError.message || 'Certificate download failed.')
    } finally {
      setDownloading('')
    }
  }

  const saveGoal = (event) => {
    event.preventDefault()

    const nextGoal = Number(goalInput)

    if (!Number.isInteger(nextGoal) || nextGoal < 1 || nextGoal > 50) {
      setGoalMessage('Choose a weekly goal between 1 and 50 lessons.')
      return
    }

    setGoal(nextGoal)
    localStorage.setItem(GOAL_KEY, String(nextGoal))
    setGoalInput('')
    setGoalMessage('Your weekly learning goal has been saved.')
  }

  const weeklyGoalProgress = Math.min(
    100,
    Math.round((totalCompletedLessons / goal) * 100)
  )

  if (isInstructor) {
    const instructorCourses = courses.filter(
      (course) =>
        (course.instructor || '').trim().toLowerCase() ===
        (user?.full_name || '').trim().toLowerCase()
    )

    return (
      <section className="ls-dashboard">
        <div className="ls-dashboard-header">
          <div>
            <span className="ls-eyebrow">INSTRUCTOR WORKSPACE</span>
            <h1>Welcome, {user?.full_name || 'Instructor'}!</h1>
            <p>Manage and review your LearnSphere teaching workspace.</p>
          </div>
          <button className="ls-logout-btn" onClick={onLogout}>
            Logout
          </button>
        </div>

        <div className="ls-stat-grid">
          <article className="ls-stat-card">
            <span className="ls-stat-icon">📚</span>
            <div>
              <strong>{instructorCourses.length}</strong>
              <span>My Courses</span>
            </div>
          </article>
          <article className="ls-stat-card">
            <span className="ls-stat-icon">🎓</span>
            <div>
              <strong>Instructor</strong>
              <span>Account Type</span>
            </div>
          </article>
          <article className="ls-stat-card">
            <span className="ls-stat-icon">✨</span>
            <div>
              <strong>LearnSphere</strong>
              <span>Teaching Workspace</span>
            </div>
          </article>
        </div>

        <div className="ls-section-heading">
          <div>
            <span className="ls-eyebrow">YOUR CONTENT</span>
            <h2>My Courses</h2>
          </div>
        </div>

        <div className="ls-course-grid">
          {instructorCourses.length ? instructorCourses.map((course) => (
            <article className="ls-course-card" key={course.course_id}>
              <div className="ls-course-icon">{course.icon || '📘'}</div>
              <div className="ls-course-card-content">
                <span className="ls-category">{course.category || 'Course'}</span>
                <h3>{course.title}</h3>
                <p>{course.description || 'Your assigned course.'}</p>
                <span className="ls-course-level">
                  {course.level || 'All levels'}
                </span>
              </div>
            </article>
          )) : (
            <div className="ls-empty">
              <span>📚</span>
              <h3>No courses assigned yet</h3>
              <p>Your assigned courses will appear here.</p>
            </div>
          )}
        </div>
      </section>
    )
  }

  return (
    <main className="ls-dashboard">
      <section className="ls-welcome">
        <div className="ls-welcome-copy">
          <span className="ls-eyebrow">YOUR LEARNING SPACE</span>
          <h1>Welcome back, {user?.full_name || 'Learner'}! 👋</h1>
          <p>Keep learning, keep growing. Your next achievement is waiting.</p>
          <div className="ls-welcome-actions">
            <button
              className="ls-primary-btn"
              onClick={() => recentCourse && openCourse(recentCourse.course)}
              disabled={!recentCourse}
            >
              Continue Learning <span>→</span>
            </button>
            <button className="ls-secondary-btn" onClick={onExplore}>
              Explore Courses
            </button>
          </div>
        </div>

        <div className="ls-welcome-art" aria-hidden="true">
          <div className="ls-art-circle">🎓</div>
          <span className="ls-art-star star-one">✦</span>
          <span className="ls-art-star star-two">✧</span>
          <span className="ls-art-book">📖</span>
        </div>
      </section>

      {error && (
        <div className="ls-alert" role="alert">
          <span>{error}</span>
          <button onClick={() => setError('')} aria-label="Dismiss error">×</button>
        </div>
      )}

      <section className="ls-stat-grid">
        <article className="ls-stat-card">
          <span className="ls-stat-icon">📚</span>
          <div>
            <strong>{loading ? '—' : courseProgress.length}</strong>
            <span>Enrolled Courses</span>
          </div>
        </article>

        <article className="ls-stat-card">
          <span className="ls-stat-icon">✅</span>
          <div>
            <strong>{loading ? '—' : totalCompletedLessons}</strong>
            <span>Lessons Completed</span>
          </div>
        </article>

        <article className="ls-stat-card">
          <span className="ls-stat-icon">🏆</span>
          <div>
            <strong>{loading ? '—' : completedCourses.length}</strong>
            <span>Courses Completed</span>
          </div>
        </article>

        <article className="ls-stat-card">
          <span className="ls-stat-icon">📈</span>
          <div>
            <strong>{loading ? '—' : `${overallProgress}%`}</strong>
            <span>Overall Progress</span>
          </div>
        </article>
      </section>

      <section className="ls-progress-panel">
        <div className="ls-panel-heading">
          <div>
            <span className="ls-eyebrow">YOUR PERFORMANCE</span>
            <h2>Learning Progress</h2>
          </div>
          <strong className="ls-progress-number">{overallProgress}%</strong>
        </div>

        <div className="ls-progress-track">
          <div
            className="ls-progress-fill"
            style={{ width: `${overallProgress}%` }}
          />
        </div>

        <p>
          {loading
            ? 'Calculating your progress...'
            : `${totalCompletedLessons} of ${totalLessons} lessons completed across your enrolled courses.`}
        </p>
      </section>

      <section className="ls-continue-section">
        <div className="ls-section-heading">
          <div>
            <span className="ls-eyebrow">PICK UP WHERE YOU LEFT OFF</span>
            <h2>Continue Learning</h2>
          </div>
        </div>

        {loading ? (
          <div className="ls-empty"><p>Loading your learning activity...</p></div>
        ) : recentCourse ? (
          <article className="ls-continue-card">
            <div className="ls-continue-icon">
              {recentCourse.course.icon || '📘'}
            </div>
            <div className="ls-continue-info">
              <span className="ls-category">
                {recentCourse.course.category || 'Learning'}
              </span>
              <h3>{recentCourse.course.title}</h3>
              <p>
                {recentCourse.completedLessons} of {recentCourse.totalLessons} lessons completed
              </p>
              <div className="ls-progress-track">
                <div
                  className="ls-progress-fill"
                  style={{ width: `${recentCourse.percentage}%` }}
                />
              </div>
              <span className="ls-progress-caption">
                {recentCourse.percentage}% completed
              </span>
            </div>
            <button
              className="ls-primary-btn ls-continue-button"
              onClick={() => openCourse(recentCourse.course)}
            >
              {recentCourse.percentage === 100 ? 'Review Course' : 'Continue →'}
            </button>
          </article>
        ) : (
          <div className="ls-empty">
            <span>🌱</span>
            <h3>Your learning journey starts here</h3>
            <p>Enroll in a course to see your progress and continue learning.</p>
            <button className="ls-primary-btn" onClick={onExplore}>
              Explore Courses
            </button>
          </div>
        )}
      </section>

      <section className="ls-learning-grid">
        <article className="ls-panel ls-goal-panel">
          <div className="ls-panel-heading">
            <div>
              <span className="ls-eyebrow">STAY CONSISTENT</span>
              <h2>Weekly Learning Goal</h2>
            </div>
            <span className="ls-goal-icon">🎯</span>
          </div>

          <div className="ls-goal-count">
            <strong>{totalCompletedLessons}</strong>
            <span>/ {goal} lessons</span>
          </div>

          <div className="ls-progress-track">
            <div
              className="ls-progress-fill ls-goal-fill"
              style={{ width: `${weeklyGoalProgress}%` }}
            />
          </div>

          <p className="ls-muted">
            {weeklyGoalProgress >= 100
              ? 'Great work! You reached your learning goal.'
              : `${Math.max(0, goal - totalCompletedLessons)} more lessons to reach your goal.`}
          </p>

          <form className="ls-goal-form" onSubmit={saveGoal}>
            <input
              type="number"
              min="1"
              max="50"
              value={goalInput}
              onChange={(event) => setGoalInput(event.target.value)}
              placeholder="Set lessons per week"
              aria-label="Weekly lesson goal"
            />
            <button type="submit" className="ls-secondary-btn">
              Save Goal
            </button>
          </form>

          {goalMessage && <small className="ls-goal-message">{goalMessage}</small>}
          <small className="ls-note">
            Progress is based on your completed lessons. The goal is saved in this browser.
          </small>
        </article>

        <article className="ls-panel ls-certificate-panel">
          <div className="ls-panel-heading">
            <div>
              <span className="ls-eyebrow">YOUR ACHIEVEMENTS</span>
              <h2>My Certificates</h2>
            </div>
            <span className="ls-goal-icon">🏅</span>
          </div>

          <div className="ls-certificate-total">
            <strong>{loading ? '—' : certificates.length}</strong>
            <span>Certificates earned</span>
          </div>

          {certificates.length ? (
            <div className="ls-certificate-list">
              {certificates.slice(0, 3).map((certificate) => (
                <div className="ls-certificate-item" key={certificate.certificate_code}>
                  <div className="ls-certificate-mini">🏆</div>
                  <div className="ls-certificate-text">
                    <strong>{certificate.courseTitle}</strong>
                    <small>{certificate.certificate_code}</small>
                  </div>
                  <button
                    type="button"
                    className="ls-download-btn"
                    disabled={downloading === certificate.certificate_code}
                    onClick={() => downloadCertificate(certificate)}
                  >
                    {downloading === certificate.certificate_code ? '...' : 'PDF ↓'}
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <p className="ls-muted">
              Pass a course assessment to earn your first certificate.
            </p>
          )}
        </article>
      </section>

      <section className="ls-courses-section" id="my-dashboard-courses">
        <div className="ls-section-heading ls-course-heading">
          <div>
            <span className="ls-eyebrow">FIND YOUR NEXT SKILL</span>
            <h2>Explore Courses</h2>
            <p>Search the catalogue and track your course status.</p>
          </div>
          <span className="ls-course-count">{filteredCourses.length} courses</span>
        </div>

        <div className="ls-course-tools">
          <label className="ls-search-box">
            <span>⌕</span>
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search courses, topics or levels..."
            />
          </label>

          <div className="ls-filter-tabs" role="group" aria-label="Course filter">
            {['All', 'Enrolled', 'Not Started'].map((item) => (
              <button
                type="button"
                key={item}
                className={filter === item ? 'active' : ''}
                onClick={() => setFilter(item)}
              >
                {item}
              </button>
            ))}
          </div>
        </div>

        {loading ? (
          <div className="ls-empty"><p>Loading courses...</p></div>
        ) : filteredCourses.length ? (
          <div className="ls-course-grid">
            {filteredCourses.map((course) => {
              const courseId = getCourseId(course)
              const progress = courseProgress.find(
                (item) => item.courseId === courseId
              )
              const enrolled = Boolean(progress)

              return (
                <article className="ls-course-card" key={courseId}>
                  <div className="ls-course-card-top">
                    <span className="ls-course-icon">
                      {course.icon || '📘'}
                    </span>
                    <span className={`ls-status ${enrolled ? 'enrolled' : 'new'}`}>
                      {enrolled ? 'Enrolled' : 'Not Started'}
                    </span>
                  </div>

                  <div className="ls-course-card-content">
                    <span className="ls-category">
                      {course.category || 'General'}
                    </span>
                    <h3>{course.title}</h3>
                    <p>
                      {course.description || 'Explore this course and build your skills.'}
                    </p>

                    <div className="ls-course-meta">
                      <span>{course.level || 'All levels'}</span>
                      <span>{course.lessons || progress?.totalLessons || 0} lessons</span>
                    </div>

                    {progress && (
                      <div className="ls-card-progress">
                        <div className="ls-progress-track">
                          <div
                            className="ls-progress-fill"
                            style={{ width: `${progress.percentage}%` }}
                          />
                        </div>
                        <small>{progress.percentage}% complete</small>
                      </div>
                    )}

                    <button
                      type="button"
                      className="ls-course-action"
                      onClick={() => openCourse(course)}
                    >
                      {enrolled ? 'Continue Course →' : 'View / Enroll →'}
                    </button>
                  </div>
                </article>
              )
            })}
          </div>
        ) : (
          <div className="ls-empty">
            <span>🔎</span>
            <h3>No courses found</h3>
            <p>Try another search term or select a different filter.</p>
            <button
              className="ls-secondary-btn"
              onClick={() => {
                setSearch('')
                setFilter('All')
              }}
            >
              Clear Filters
            </button>
          </div>
        )}
      </section>

      <div className="ls-dashboard-footer-actions">
        <button className="ls-secondary-btn" onClick={loadDashboard}>
          ↻ Refresh Dashboard
        </button>
        <button className="ls-logout-btn" onClick={onLogout}>
          Logout
        </button>
      </div>
    </main>
  )
}

export default Dashboard
