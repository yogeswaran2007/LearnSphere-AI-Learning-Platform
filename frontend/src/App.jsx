
import { useState, useEffect, useRef } from 'react'
import './App.css'
import Dashboard from './Dashboard'

const API_URL = 'http://127.0.0.1:8000'

// Safely load YouTube IFrame API
let youtubeApiPromise = null

const loadYouTubeAPI = () => {
  if (window.YT?.Player) {
    return Promise.resolve(window.YT)
  }

  if (youtubeApiPromise) {
    return youtubeApiPromise
  }

  youtubeApiPromise = new Promise((resolve, reject) => {
    const previousCallback = window.onYouTubeIframeAPIReady

    const timeout = window.setTimeout(() => {
      youtubeApiPromise = null
      reject(new Error('YouTube player API loading timed out.'))
    }, 15000)

    window.onYouTubeIframeAPIReady = () => {
      if (typeof previousCallback === 'function') {
        previousCallback()
      }

      window.clearTimeout(timeout)

      if (window.YT?.Player) {
        resolve(window.YT)
      } else {
        youtubeApiPromise = null
        reject(new Error('YouTube player API could not initialize.'))
      }
    }

    const existingScript = document.querySelector(
      'script[src="https://www.youtube.com/iframe_api"]'
    )

    if (!existingScript) {
      const script = document.createElement('script')
      script.src = 'https://www.youtube.com/iframe_api'
      script.async = true

      script.onerror = () => {
        window.clearTimeout(timeout)
        youtubeApiPromise = null
        reject(new Error('Unable to load YouTube player API.'))
      }

      document.head.appendChild(script)
    }
  })

  return youtubeApiPromise
}

// Read saved user session
const getSavedUser = () => {
  try {
    const savedUser = localStorage.getItem('user')
    return savedUser ? JSON.parse(savedUser) : null
  } catch {
    return null
  }
}

// Course display settings
const courseDisplay = {
  Programming: { icon: '🐍', color: 'blue' },
  AI: { icon: '🤖', color: 'blue' },
  'Artificial Intelligence': { icon: '🤖', color: 'blue' },
  'Data Science': { icon: '📊', color: 'blue' },
  'Web Development': { icon: '⚛️', color: 'blue' }
}

const categories = [
  'All Courses',
  'Programming',
  'Artificial Intelligence',
  'Data Science',
  'Web Development'
]

function App() {
  // Course states
  const [courses, setCourses] = useState([])
  const [isLoadingCourses, setIsLoadingCourses] = useState(true)
  const [courseError, setCourseError] = useState('')

  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('All Courses')
  const [selectedCourse, setSelectedCourse] = useState(null)
  const [showDashboard, setShowDashboard] = useState(false)

  // Authentication and profile states
  const [currentUser, setCurrentUser] = useState(getSavedUser)
  const [showProfileMenu, setShowProfileMenu] = useState(false)

  // Registration states
  const [showRegister, setShowRegister] = useState(false)

  const [student, setStudent] = useState({
    name: '',
    email: '',
    password: '',
    confirmPassword: '',
    role: 'student'
  })

  const [registerMessage, setRegisterMessage] = useState('')
  const [isRegistering, setIsRegistering] = useState(false)

  // Login states
  const [showLogin, setShowLogin] = useState(false)

  const [loginData, setLoginData] = useState({
    email: '',
    password: ''
  })

  const [loginMessage, setLoginMessage] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [isLoggingIn, setIsLoggingIn] = useState(false)

  // Learning states
  const [learningCourse, setLearningCourse] = useState(null)
  const [lessons, setLessons] = useState([])
  const [isLoadingLessons, setIsLoadingLessons] = useState(false)
  const [learningMessage, setLearningMessage] = useState('')
  const [completingLessonId, setCompletingLessonId] = useState(null)

  // Video states
  const [videoData, setVideoData] = useState(null)
  const [isLoadingVideo, setIsLoadingVideo] = useState(false)
  const [isCompletingVideo, setIsCompletingVideo] = useState(false)
  const [videoMessage, setVideoMessage] = useState('')

  const [selectedLesson, setSelectedLesson] = useState(null)

  // Assessment states
  const [assessmentQuestions, setAssessmentQuestions] = useState([])
  const [assessmentAnswers, setAssessmentAnswers] = useState({})
  const [assessmentResult, setAssessmentResult] = useState(null)
  const [isLoadingAssessment, setIsLoadingAssessment] = useState(false)
  const [isSubmittingAssessment, setIsSubmittingAssessment] = useState(false)
  const [assessmentMessage, setAssessmentMessage] = useState('')

  // YouTube player refs
  const videoContainerRef = useRef(null)
  const videoPlayerRef = useRef(null)
  const videoCompletionStartedRef = useRef(false)

  // API authentication headers
  const getAuthHeaders = () => {
    const token = localStorage.getItem('access_token')

    if (!token) {
      throw new Error('Please log in to continue.')
    }

    return {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json'
    }
  }

  // API error helper
  const getErrorMessage = (data, fallback) => {
    if (typeof data?.detail === 'string') {
      return data.detail
    }

    if (Array.isArray(data?.detail)) {
      return data.detail.map((item) => item.msg).join(', ')
    }

    return data?.message || fallback
  }

  // Fetch course video status
  const fetchVideoStatus = async (courseId) => {
    setIsLoadingVideo(true)

    try {
      const response = await fetch(
        `${API_URL}/api/courses/${courseId}/video`,
        { headers: getAuthHeaders() }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Unable to load course video.')
        )
      }

      setVideoData(data)
      return data
    } finally {
      setIsLoadingVideo(false)
    }
  }

  // Open course learning
  const openCourseLearning = (course) => {
    if (!currentUser) {
      setSelectedCourse(null)
      setShowLogin(true)
      setLoginMessage('Please log in to enroll in this course.')
      return
    }

    if (currentUser.role !== 'student') {
      setLearningMessage(
        'Only student accounts can enroll in courses.'
      )
      return
    }

    setLearningCourse(course)
    setSelectedCourse(null)
    setIsLoadingLessons(true)
    setLearningMessage('Enrolling and loading your lessons...')
    setLessons([])
    setVideoData(null)
    setVideoMessage('')
    setSelectedLesson(null)
    setAssessmentQuestions([])
    setAssessmentAnswers({})
    setAssessmentResult(null)
    setAssessmentMessage('')
    setShowDashboard(false)

    videoCompletionStartedRef.current = false

    const loadCourse = async () => {
      try {
        const headers = getAuthHeaders()

        const enrollResponse = await fetch(
          `${API_URL}/api/courses/${course.course_id}/enroll`,
          {
            method: 'POST',
            headers
          }
        )

        const enrollData = await enrollResponse.json()

        if (
          !enrollResponse.ok &&
          enrollResponse.status !== 409
        ) {
          throw new Error(
            getErrorMessage(
              enrollData,
              'Course enrollment failed.'
            )
          )
        }

        const lessonsResponse = await fetch(
          `${API_URL}/api/courses/${course.course_id}/lessons`,
          { headers: getAuthHeaders() }
        )

        const lessonsData = await lessonsResponse.json()

        if (!lessonsResponse.ok) {
          throw new Error(
            getErrorMessage(
              lessonsData,
              'Unable to load lessons.'
            )
          )
        }

        setLessons(
          Array.isArray(lessonsData.lessons)
            ? lessonsData.lessons
            : []
        )

        setLearningMessage(
          enrollResponse.status === 409
            ? 'You are already enrolled. Continue learning!'
            : enrollData.message ||
              'Enrollment successful. Start learning!'
        )

        const certificateTask = fetch(
          `${API_URL}/api/courses/${course.course_id}/certificate`,
          { headers: getAuthHeaders() }
        )
          .then(async (response) => {
            if (!response.ok) return

            const certData = await response.json()

            if (certData.certificate) {
              setAssessmentResult({
                passed: true,
                result: 'PASS',
                score: null,
                message:
                  'You have already earned this course certificate.',
                certificate: certData.certificate
              })
            }
          })
          .catch((error) => {
            console.warn(
              'Unable to restore certificate state:',
              error
            )
          })

        const videoTask = fetchVideoStatus(
          course.course_id
        ).catch((error) => {
          setVideoMessage(
            error.message || 'Unable to load course video.'
          )
        })

        await Promise.allSettled([
          certificateTask,
          videoTask
        ])
      } catch (error) {
        console.error('Course learning error:', error)

        setLearningMessage(
          error.message || 'Unable to open this course.'
        )
      } finally {
        setIsLoadingLessons(false)
      }
    }

    loadCourse()
  }

  // Complete lesson
  const handleCompleteLesson = async (lessonId) => {
    if (!learningCourse) return false

    setCompletingLessonId(lessonId)
    setLearningMessage('')

    try {
      const response = await fetch(
        `${API_URL}/api/lessons/${lessonId}/complete`,
        {
          method: 'POST',
          headers: getAuthHeaders()
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(
            data,
            'Unable to complete lesson.'
          )
        )
      }

      const lessonsResponse = await fetch(
        `${API_URL}/api/courses/${learningCourse.course_id}/lessons`,
        { headers: getAuthHeaders() }
      )

      const lessonsData = await lessonsResponse.json()

      if (!lessonsResponse.ok) {
        throw new Error(
          getErrorMessage(
            lessonsData,
            'Unable to refresh lessons.'
          )
        )
      }

      const refreshedLessons = Array.isArray(
        lessonsData.lessons
      )
        ? lessonsData.lessons
        : []

      setLessons(refreshedLessons)

      const refreshedSelectedLesson =
        refreshedLessons.find(
          (lesson) => lesson.lesson_id === lessonId
        )

      if (refreshedSelectedLesson) {
        setSelectedLesson(refreshedSelectedLesson)
      }

      try {
        await fetchVideoStatus(
          learningCourse.course_id
        )
      } catch (videoError) {
        setVideoMessage(
          videoError.message ||
            'Unable to refresh video status.'
        )
      }

      setLearningMessage(
        data.message || 'Lesson completed successfully!'
      )

      return true
    } catch (error) {
      console.error('Lesson completion error:', error)

      setLearningMessage(
        error.message || 'Unable to complete lesson.'
      )

      return false
    } finally {
      setCompletingLessonId(null)
    }
  }

  // Load assessment
  const loadAssessment = async () => {
    if (!learningCourse) return

    setIsLoadingAssessment(true)
    setAssessmentMessage('')

    try {
      const response = await fetch(
        `${API_URL}/api/courses/${learningCourse.course_id}/assessment`,
        { headers: getAuthHeaders() }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(
            data,
            'Unable to load assessment.'
          )
        )
      }

      setAssessmentQuestions(
        Array.isArray(data.questions)
          ? data.questions
          : []
      )

      setAssessmentAnswers({})
      setAssessmentResult(null)
    } catch (error) {
      setAssessmentMessage(
        error.message || 'Unable to load assessment.'
      )
    } finally {
      setIsLoadingAssessment(false)
    }
  }

  // Submit assessment
  const submitAssessment = async (event) => {
    event.preventDefault()

    if (
      assessmentQuestions.some(
        (question) =>
          !assessmentAnswers[question.question_id]
      )
    ) {
      setAssessmentMessage(
        'Please answer all 10 questions before submitting.'
      )
      return
    }

    setIsSubmittingAssessment(true)
    setAssessmentMessage('')

    try {
      const response = await fetch(
        `${API_URL}/api/courses/${learningCourse.course_id}/assessment/submit`,
        {
          method: 'POST',
          headers: getAuthHeaders(),
          body: JSON.stringify({
            answers: assessmentAnswers
          })
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(
            data,
            'Assessment submission failed.'
          )
        )
      }

      setAssessmentResult(data)

      setAssessmentMessage(
        data.message || 'Assessment submitted.'
      )
    } catch (error) {
      setAssessmentMessage(
        error.message || 'Assessment submission failed.'
      )
    } finally {
      setIsSubmittingAssessment(false)
    }
  }

  // Download certificate PDF
  const downloadCertificate = async (certificate) => {
    try {
      const response = await fetch(
        `${API_URL}${certificate.download_url}`,
        {
          headers: {
            Authorization:
              `Bearer ${localStorage.getItem('access_token')}`
          }
        }
      )

      if (!response.ok) {
        const data = await response.json().catch(() => ({}))

        throw new Error(
          data.detail || 'Unable to download certificate.'
        )
      }

      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)

      const link = document.createElement('a')
      link.href = url
      link.download =
        `LearnSphere-${certificate.certificate_code}.pdf`

      document.body.appendChild(link)
      link.click()
      link.remove()

      window.URL.revokeObjectURL(url)
    } catch (error) {
      setAssessmentMessage(
        error.message || 'Certificate download failed.'
      )
    }
  }

  // Save video completion only when video reaches ENDED
  const handleVideoEnded = async () => {
    if (
      !learningCourse ||
      videoCompletionStartedRef.current
    ) {
      return
    }

    videoCompletionStartedRef.current = true
    setIsCompletingVideo(true)
    setVideoMessage('Saving video completion...')

    try {
      const response = await fetch(
        `${API_URL}/api/courses/${learningCourse.course_id}/video/complete`,
        {
          method: 'POST',
          headers: getAuthHeaders()
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(
            data,
            'Unable to save video completion.'
          )
        )
      }

      setVideoData((previous) => ({
        ...(previous || {}),
        status: 'success',
        is_unlocked: true,
        is_completed: true,
        video_id:
          data.video_id || previous?.video_id
      }))

      setVideoMessage(
        data.message ||
          'Video completed! Assessment is unlocked.'
      )

      await loadAssessment()
    } catch (error) {
      console.error('Video completion error:', error)

      videoCompletionStartedRef.current = false

      setVideoMessage(
        error.message || 'Unable to save video completion.'
      )
    } finally {
      setIsCompletingVideo(false)
    }
  }

  // Initialize YouTube player
  useEffect(() => {
    if (
      !learningCourse ||
      !videoData?.is_unlocked ||
      videoData?.is_completed ||
      !videoData?.video_id
    ) {
      return undefined
    }

    let cancelled = false
    let player = null

    const initializePlayer = async () => {
      try {
        setVideoMessage('Loading YouTube video player...')

        const YT = await loadYouTubeAPI()

        if (
          cancelled ||
          !videoContainerRef.current
        ) {
          return
        }

        if (videoPlayerRef.current) {
          videoPlayerRef.current.destroy()
          videoPlayerRef.current = null
        }

        videoCompletionStartedRef.current = false

        videoContainerRef.current.innerHTML =
          '<div class="youtube-player-target" style="width:100%;height:100%;"></div>'

        const playerTarget =
          videoContainerRef.current.querySelector(
            '.youtube-player-target'
          )

        player = new YT.Player(playerTarget, {
          videoId: String(videoData.video_id),
          width: '100%',
          height: '100%',

          playerVars: {
            autoplay: 0,
            controls: 1,
            playsinline: 1,
            rel: 0,
            enablejsapi: 1,
            origin: window.location.origin
          },

          events: {
            onReady: () => {
              if (cancelled) return

              setVideoMessage(
                'Video player is ready. Press Play to begin.'
              )
            },

            onStateChange: (event) => {
              if (
                !cancelled &&
                event.data === YT.PlayerState.ENDED
              ) {
                handleVideoEnded()
              }
            },

            onError: (event) => {
              if (cancelled) return

              const errorMessages = {
                2: 'Invalid YouTube video ID. Please check the database video URL.',
                5: 'This video cannot be played in the HTML5 player.',
                100: 'This video is unavailable, private, or deleted.',
                101: 'The video owner does not allow embedded playback.',
                150: 'The video owner does not allow embedded playback.'
              }

              setVideoMessage(
                errorMessages[event.data] ||
                  `YouTube player error (${event.data}).`
              )

              console.error(
                'YouTube Player Error:',
                event.data
              )
            }
          }
        })

        videoPlayerRef.current = player
      } catch (error) {
        console.error(
          'YouTube initialization error:',
          error
        )

        if (!cancelled) {
          setVideoMessage(
            error.message ||
              'Unable to initialize YouTube player.'
          )
        }
      }
    }

    initializePlayer()

    return () => {
      cancelled = true

      if (player) {
        player.destroy()
      }

      if (videoPlayerRef.current === player) {
        videoPlayerRef.current = null
      }
    }
  }, [
    learningCourse?.course_id,
    videoData?.video_id,
    videoData?.is_unlocked,
    videoData?.is_completed
  ])

  // Fetch courses
  useEffect(() => {
    const fetchCourses = async () => {
      try {
        setIsLoadingCourses(true)
        setCourseError('')

        const response = await fetch(
          `${API_URL}/api/courses`
        )

        const data = await response.json()

        if (!response.ok) {
          throw new Error(
            data.detail || 'Unable to load courses.'
          )
        }

        if (!Array.isArray(data.courses)) {
          throw new Error(
            'Invalid course data received from server.'
          )
        }

        const formattedCourses = data.courses.map(
          (course) => {
            const display =
              courseDisplay[course.category] || {
                icon: '📚',
                color: 'blue'
              }

            return {
              course_id: course.course_id,
              title: course.title,
              description:
                course.description ||
                'Explore this course and improve your skills.',
              category:
                course.category === 'AI'
                  ? 'Artificial Intelligence'
                  : course.category,
              level: course.level,
              lessons: course.lessons || 0,
              rating: course.rating || 'New',
              price: 'Free',
              icon: display.icon,
              color: display.color,
              instructor:
                course.instructor_name ||
                'LearnSphere Instructor'
            }
          }
        )

        setCourses(formattedCourses)
      } catch (error) {
        console.error('Course loading error:', error)

        setCourseError(
          error.message ||
            'Unable to connect to LearnSphere server.'
        )
      } finally {
        setIsLoadingCourses(false)
      }
    }

    fetchCourses()
  }, [])

  // Search and category filter
  const filteredCourses = courses.filter((course) => {
    const matchesCategory =
      category === 'All Courses' ||
      course.category === category

    const matchesSearch =
      `${course.title} ${course.category} ${course.instructor}`
        .toLowerCase()
        .includes(search.toLowerCase())

    return matchesCategory && matchesSearch
  })

  // Registration
  const handleRegister = async (event) => {
    event.preventDefault()
    setRegisterMessage('')

    if (
      !student.name.trim() ||
      !student.email.trim() ||
      !student.password ||
      !student.confirmPassword
    ) {
      setRegisterMessage('Please fill all fields.')
      return
    }

    if (student.password.length < 8) {
      setRegisterMessage(
        'Password must contain at least 8 characters.'
      )
      return
    }

    if (student.password !== student.confirmPassword) {
      setRegisterMessage('Passwords do not match.')
      return
    }

    try {
      setIsRegistering(true)

      const response = await fetch(
        `${API_URL}/api/register`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            full_name: student.name.trim(),
            email: student.email.trim(),
            password: student.password,
            role: student.role
          })
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Registration failed.')
        )
      }

      setRegisterMessage(
        data.message ||
          'Registration successful! Welcome to LearnSphere.'
      )

      setStudent({
        name: '',
        email: '',
        password: '',
        confirmPassword: '',
        role: 'student'
      })
    } catch (error) {
      console.error('Registration error:', error)

      setRegisterMessage(
        error.message || 'Unable to connect to the server.'
      )
    } finally {
      setIsRegistering(false)
    }
  }

  // Login
  const handleLogin = async (event) => {
    event.preventDefault()
    setLoginMessage('')

    if (
      !loginData.email.trim() ||
      !loginData.password
    ) {
      setLoginMessage(
        'Please enter email and password.'
      )
      return
    }

    try {
      setIsLoggingIn(true)

      const response = await fetch(
        `${API_URL}/api/login`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            email: loginData.email.trim(),
            password: loginData.password
          })
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Login failed.')
        )
      }

      if (!data.access_token || !data.user) {
        throw new Error(
          'Invalid login response from server.'
        )
      }

      localStorage.setItem(
        'access_token',
        data.access_token
      )

      localStorage.setItem(
        'user',
        JSON.stringify(data.user)
      )

      setCurrentUser(data.user)
      setShowLogin(false)
      setShowProfileMenu(false)
      setLoginMessage('')

      setLoginData({
        email: '',
        password: ''
      })

      setShowPassword(false)
    } catch (error) {
      console.error('Login error:', error)

      setLoginMessage(
        error.message || 'Unable to connect to the server.'
      )
    } finally {
      setIsLoggingIn(false)
    }
  }

  // Logout
  const handleLogout = () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('user')

    setCurrentUser(null)
    setShowDashboard(false)
    setShowProfileMenu(false)
    setShowLogin(false)
    setSelectedCourse(null)
    setLearningCourse(null)
    setLessons([])
    setVideoData(null)
    setSelectedLesson(null)
    setAssessmentQuestions([])
    setAssessmentAnswers({})
    setAssessmentResult(null)

    setLoginMessage('')
    setRegisterMessage('')
  }

  // Profile initials
  const getInitials = (name) => {
    if (!name) return 'U'

    return name
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map((word) => word[0].toUpperCase())
      .join('')
  }

  return (
    <div className="app">

      {/* Navbar */}
      <header className="navbar">
        <a className="brand" href="#">
          <span className="brand-icon">L</span>
          LearnSphere
        </a>

        <nav className="nav-links">
          <a
            className={!showDashboard ? 'active' : ''}
            href="#"
            onClick={() => setShowDashboard(false)}
          >
            Home
          </a>

          {currentUser && (
            <a
              className={showDashboard ? 'active' : ''}
              href="#dashboard"
              onClick={(event) => {
                event.preventDefault()
                setShowDashboard(true)
                setSelectedCourse(null)
                setLearningCourse(null)
              }}
            >
              Dashboard
            </a>
          )}

          <a
            href="#courses"
            onClick={() => setShowDashboard(false)}
          >
            Explore Courses
          </a>

          <a href="#about">About</a>
        </nav>

        <div className="nav-actions">
          {currentUser ? (
            <div className="profile-container">
              <button
                type="button"
                className="profile-button"
                onClick={() =>
                  setShowProfileMenu(!showProfileMenu)
                }
              >
                <span className="profile-user-name">
                  {currentUser.full_name}
                </span>

                <span className="profile-arrow">
                  {showProfileMenu ? '▲' : '▼'}
                </span>
              </button>

              {showProfileMenu && (
                <div className="profile-dropdown">
                  <div className="profile-dropdown-header">
                    <span className="profile-avatar profile-avatar-large">
                      {getInitials(currentUser.full_name)}
                    </span>

                    <div>
                      <strong>{currentUser.full_name}</strong>
                      <small>{currentUser.email}</small>
                    </div>
                  </div>

                  <div className="profile-divider" />

                  <div className="profile-role">
                    <span>Account Type</span>

                    <strong>
                      {currentUser.role
                        ? currentUser.role
                            .charAt(0)
                            .toUpperCase() +
                          currentUser.role.slice(1)
                        : 'User'}
                    </strong>
                  </div>

                  <button
                    type="button"
                    className="logout-btn"
                    style={{ marginBottom: '8px' }}
                    onClick={() => {
                      setShowDashboard(true)
                      setShowProfileMenu(false)
                      setSelectedCourse(null)
                      setLearningCourse(null)
                    }}
                  >
                    ◫ Dashboard
                  </button>

                  <button
                    type="button"
                    className="logout-btn"
                    onClick={handleLogout}
                  >
                    ↪ Logout
                  </button>
                </div>
              )}
            </div>
          ) : (
            <>
              <button
                className="login-btn"
                onClick={() => {
                  setShowLogin(true)
                  setShowRegister(false)
                  setLoginMessage('')
                }}
              >
                Log In
              </button>

              <button
                className="signup-btn"
                onClick={() => {
                  setShowRegister(true)
                  setShowLogin(false)
                  setRegisterMessage('')
                }}
              >
                Get Started
              </button>
            </>
          )}
        </div>
      </header>

      <main>
        {currentUser && showDashboard && (
          <Dashboard
            user={currentUser}
            courses={courses}
            onOpenCourse={openCourseLearning}
            onLogout={handleLogout}
            onExplore={() => setShowDashboard(false)}
          />
        )}

        {!showDashboard && (
          <>
            {/* Hero Section */}
            <section className="hero">
              <div className="hero-content">
                <span className="eyebrow">
                  ✦ LEARN • GROW • ACHIEVE
                </span>

                <h1>
                  Discover Your Next Skill.
                  <br />
                  <span>Learn Without Limits.</span>
                </h1>

                <p>
                  Explore expert-led courses, develop new skills
                  and build your future with LearnSphere.
                </p>

                <div className="hero-actions">
                  <a href="#courses" className="primary-btn">
                    Explore Courses →
                  </a>

                  <a href="#about" className="secondary-btn">
                    Learn More
                  </a>
                </div>

                <div className="hero-stats">
                  <div>
                    <strong>100+</strong>
                    <small>Courses</small>
                  </div>

                  <div>
                    <strong>50+</strong>
                    <small>Instructors</small>
                  </div>

                  <div>
                    <strong>1K+</strong>
                    <small>Learners</small>
                  </div>
                </div>
              </div>

              <div className="hero-art">
                <div className="art-circle">🎓</div>

                <div className="floating-card card-one">
                  📚 Learn something new
                </div>

                <div className="floating-card card-two">
                  ⭐ Build your future
                </div>

                <div className="art-caption">
                  Your learning journey starts here.
                </div>
              </div>
            </section>

            {/* Courses Section */}
            <section className="courses-section" id="courses">
              <div className="section-heading">
                <div>
                  <span className="section-label">
                    START LEARNING TODAY
                  </span>

                  <h2>Explore Popular Courses</h2>

                  <p>
                    Find the right course to achieve your learning goals.
                  </p>
                </div>

                <span className="view-all">
                  {filteredCourses.length} Courses Found
                </span>
              </div>

              <div className="search-bar">
                <span>🔍</span>

                <input
                  type="text"
                  value={search}
                  onChange={(event) =>
                    setSearch(event.target.value)
                  }
                  placeholder="Search courses, skills or instructors..."
                />

                <button
                  onClick={() => setSearch(search.trim())}
                >
                  Search
                </button>
              </div>

              <div className="category-list">
                {categories.map((item) => (
                  <button
                    key={item}
                    className={`category ${
                      category === item
                        ? 'active-category'
                        : ''
                    }`}
                    onClick={() => setCategory(item)}
                  >
                    {item}
                  </button>
                ))}
              </div>

              <div className="course-grid">
                {isLoadingCourses ? (
                  <p>Loading courses from LearnSphere...</p>
                ) : courseError ? (
                  <p>{courseError}</p>
                ) : filteredCourses.length > 0 ? (
                  filteredCourses.map((course) => (
                    <article
                      className="course-card"
                      key={course.course_id}
                    >
                      <div
                        className={`course-image ${
                          course.color || 'blue'
                        }`}
                      >
                        <span className="course-icon">
                          {course.icon}
                        </span>

                        <span className="course-tag">
                          {course.category}
                        </span>
                      </div>

                      <div className="course-info">
                        <div className="course-meta">
                          <span>{course.level}</span>

                          <span>
                            📖{' '}
                            {course.lessons > 0
                              ? `${course.lessons} lessons`
                              : 'Lessons coming soon'}
                          </span>
                        </div>

                        <h3>{course.title}</h3>

                        <div className="course-bottom">
                          <span>⭐ {course.rating}</span>
                          <strong>{course.price}</strong>
                        </div>

                        <button
                          className="enroll-btn"
                          onClick={() =>
                            setSelectedCourse(course)
                          }
                        >
                          View Course →
                        </button>
                      </div>
                    </article>
                  ))
                ) : (
                  <p>
                    No courses found. Try another search or category.
                  </p>
                )}
              </div>
            </section>

            {/* About Section */}
            <section className="about-section" id="about">
              <span className="section-label">
                ABOUT LEARNSPHERE
              </span>

              <h2>
                Learning made simple. Growth made possible.
              </h2>

              <p>
                LearnSphere brings students and instructors together
                in one learning community.
              </p>
            </section>
          </>
        )}
      </main>

      {/* Course Details Popup */}
      {selectedCourse && (
        <div
          className="modal-overlay"
          onClick={() => setSelectedCourse(null)}
        >
          <div
            className="course-modal"
            onClick={(event) => event.stopPropagation()}
          >
            <button
              className="modal-close"
              onClick={() => setSelectedCourse(null)}
            >
              ✕
            </button>

            <h2>{selectedCourse.title}</h2>

            <p>{selectedCourse.description}</p>

            <p>
              <strong>Instructor:</strong>{' '}
              {selectedCourse.instructor}
            </p>

            <p>
              <strong>Category:</strong>{' '}
              {selectedCourse.category}
            </p>

            <p>
              <strong>Level:</strong> {selectedCourse.level}
            </p>

            <p>
              <strong>Lessons:</strong>{' '}
              {selectedCourse.lessons > 0
                ? selectedCourse.lessons
                : 'Coming soon'}
            </p>

            <p>
              <strong>Price:</strong> {selectedCourse.price}
            </p>

            <button
              className="signup-btn"
              onClick={() =>
                openCourseLearning(selectedCourse)
              }
              disabled={isLoadingLessons}
            >
              Enroll Now
            </button>
          </div>
        </div>
      )}

      {/* Course Learning Popup */}
      {learningCourse && (
        <div
          className="modal-overlay"
          onClick={() => {
            setLearningCourse(null)
            setLearningMessage('')
            setVideoMessage('')
          }}
        >
          <div
            className="course-modal learning-modal"
            onClick={(event) => event.stopPropagation()}
            style={{
              width: 'min(900px, 94vw)',
              maxHeight: '88vh',
              overflowY: 'auto'
            }}
          >
            <button
              className="modal-close"
              onClick={() => {
                setLearningCourse(null)
                setLearningMessage('')
                setVideoMessage('')
              }}
            >
              ✕
            </button>

            <span className="section-label">
              YOUR LEARNING JOURNEY
            </span>

            <h2>{learningCourse.title}</h2>

            <p>
              Complete each lesson in order. The course video unlocks
              after all lessons are completed.
            </p>

            {selectedLesson ? (
              <section
                className="lesson-reading-screen"
                style={{
                  marginTop: '20px',
                  padding: '24px',
                  border: '1px solid #dbe3ed',
                  borderRadius: '16px',
                  background: '#f8fafc'
                }}
              >
                <button
                  type="button"
                  className="login-btn"
                  onClick={() => setSelectedLesson(null)}
                  style={{ marginBottom: '18px' }}
                >
                  ← Back to Lessons
                </button>

                <span className="section-label">
                  LESSON {selectedLesson.lesson_order}
                </span>

                <h2 style={{ marginTop: '8px' }}>
                  {selectedLesson.title}
                </h2>

                <div
                  style={{
                    whiteSpace: 'pre-wrap',
                    lineHeight: 1.85,
                    color: '#334155',
                    margin: '18px 0',
                    fontSize: '16px'
                  }}
                >
                  {selectedLesson.content ||
                    'Lesson notes are being prepared. Please check back soon.'}
                </div>

                {!selectedLesson.is_completed ? (
                  <button
                    type="button"
                    className="signup-btn"
                    disabled={
                      completingLessonId ===
                      selectedLesson.lesson_id
                    }
                    onClick={async () => {
                      const completed =
                        await handleCompleteLesson(
                          selectedLesson.lesson_id
                        )

                      if (completed) {
                        setSelectedLesson(null)
                      }
                    }}
                  >
                    {completingLessonId ===
                    selectedLesson.lesson_id
                      ? 'Saving...'
                      : 'Mark Lesson as Completed'}
                  </button>
                ) : (
                  <p
                    style={{
                      color: '#15803d',
                      fontWeight: 600
                    }}
                  >
                    ✓ This lesson is already completed.
                  </p>
                )}

                {learningMessage && (
                  <p
                    className="register-message"
                    role="status"
                  >
                    {learningMessage}
                  </p>
                )}
              </section>
            ) : (
              <>
                {/* Lessons */}
                {isLoadingLessons ? (
                  <p>Loading your lessons...</p>
                ) : (
                  <div
                    style={{
                      display: 'grid',
                      gap: '12px',
                      marginTop: '20px'
                    }}
                  >
                    {lessons.map((lesson) => (
                      <div
                        key={lesson.lesson_id}
                        style={{
                          border: '1px solid #dce3ee',
                          borderRadius: '12px',
                          padding: '16px',
                          background: lesson.is_completed
                            ? '#f0fdf4'
                            : '#fff'
                        }}
                      >
                        <div
                          style={{
                            display: 'flex',
                            justifyContent: 'space-between',
                            gap: '12px',
                            flexWrap: 'wrap',
                            alignItems: 'center'
                          }}
                        >
                          <div>
                            <strong>
                              Lesson {lesson.lesson_order}:{' '}
                              {lesson.title}
                            </strong>

                            <p
                              style={{
                                margin: '6px 0 0',
                                color: '#64748b'
                              }}
                            >
                              {lesson.is_completed
                                ? 'Completed'
                                : lesson.is_unlocked
                                  ? 'Available to learn'
                                  : 'Locked — complete the previous lesson first'}
                            </p>
                          </div>

                          <span
                            style={{
                              fontWeight: 600,
                              color: lesson.is_completed
                                ? '#15803d'
                                : lesson.is_unlocked
                                  ? '#2563eb'
                                  : '#64748b'
                            }}
                          >
                            {lesson.is_completed
                              ? '✓ Completed'
                              : lesson.is_unlocked
                                ? '🔓 Unlocked'
                                : '🔒 Locked'}
                          </span>
                        </div>

                        {lesson.is_unlocked && (
                          <button
                            type="button"
                            className="signup-btn"
                            style={{ marginTop: '10px' }}
                            onClick={() =>
                              setSelectedLesson(lesson)
                            }
                          >
                            {lesson.is_completed
                              ? 'Review Lesson'
                              : 'Read Lesson'}
                          </button>
                        )}
                      </div>
                    ))}
                  </div>
                )}

                {learningMessage && (
                  <p
                    className="register-message"
                    role="status"
                  >
                    {learningMessage}
                  </p>
                )}

                {/* Course Video */}
                <div
                  style={{
                    borderTop: '1px solid #e2e8f0',
                    marginTop: '24px',
                    paddingTop: '20px'
                  }}
                >
                  <h3>Course Video</h3>

                  {isLoadingVideo ? (
                    <p>Checking video unlock status...</p>
                  ) : videoData?.is_unlocked ? (
                    <>
                      <h4>
                        {videoData.video_title || 'Course video'}
                      </h4>

                      {videoData.is_completed ? (
                        <p
                          style={{
                            color: '#15803d',
                            fontWeight: 600
                          }}
                        >
                          ✓ Video completed. Assessment is unlocked.
                        </p>
                      ) : (
                        <>
                          <div
                            ref={videoContainerRef}
                            style={{
                              width: '100%',
                              aspectRatio: '16 / 9',
                              minHeight: '250px',
                              background: '#000',
                              borderRadius: '12px',
                              overflow: 'hidden',
                              position: 'relative'
                            }}
                          />

                          <p
                            style={{
                              color: '#64748b',
                              marginTop: '8px'
                            }}
                          >
                            Video completion is saved automatically
                            when the YouTube player reaches the end.
                          </p>

                          {videoData.video_url && (
                            <p>
                              <a
                                href={videoData.video_url}
                                target="_blank"
                                rel="noreferrer"
                              >
                                Video not loading? Watch on YouTube ↗
                              </a>
                            </p>
                          )}
                        </>
                      )}
                    </>
                  ) : (
                    <p style={{ color: '#64748b' }}>
                      {videoData?.message ||
                        'Complete all lessons to unlock the course video.'}
                    </p>
                  )}

                  {isCompletingVideo && (
                    <p>Saving video completion...</p>
                  )}

                  {videoMessage && (
                    <p
                      className="register-message"
                      role="status"
                    >
                      {videoMessage}
                    </p>
                  )}
                </div>

                {/* Assessment */}
                <div
                  style={{
                    borderTop: '1px solid #e2e8f0',
                    marginTop: '24px',
                    paddingTop: '20px'
                  }}
                >
                  <h3>Course Assessment</h3>

                  {!videoData?.is_completed ? (
                    <p style={{ color: '#64748b' }}>
                      Complete the course video to unlock the assessment.
                    </p>
                  ) : assessmentQuestions.length === 0 ? (
                    <>
                      <p>
                        Video completed. You can now start the
                        10-question assessment.
                      </p>

                      <button
                        className="signup-btn"
                        onClick={loadAssessment}
                        disabled={isLoadingAssessment}
                      >
                        {isLoadingAssessment
                          ? 'Loading...'
                          : 'Start Assessment'}
                      </button>
                    </>
                  ) : (
                    <form onSubmit={submitAssessment}>
                      <p>
                        10 questions · 10 marks each · 50 marks
                        required to pass.
                      </p>

                      {assessmentQuestions.map(
                        (question, index) => (
                          <div
                            key={question.question_id}
                            style={{
                              border: '1px solid #dbe3ed',
                              borderRadius: '12px',
                              padding: '15px',
                              margin: '12px 0'
                            }}
                          >
                            <strong>
                              {index + 1}. {question.question_text}
                            </strong>

                            {['A', 'B', 'C', 'D'].map(
                              (letter) => (
                                <label
                                  key={letter}
                                  style={{
                                    display: 'block',
                                    marginTop: '9px',
                                    cursor: 'pointer'
                                  }}
                                >
                                  <input
                                    type="radio"
                                    name={`question-${question.question_id}`}
                                    value={letter}
                                    checked={
                                      assessmentAnswers[
                                        question.question_id
                                      ] === letter
                                    }
                                    onChange={() =>
                                      setAssessmentAnswers(
                                        (old) => ({
                                          ...old,
                                          [question.question_id]:
                                            letter
                                        })
                                      )
                                    }
                                  />{' '}
                                  {
                                    question[
                                      `option_${letter.toLowerCase()}`
                                    ]
                                  }
                                </label>
                              )
                            )}
                          </div>
                        )
                      )}

                      <button
                        className="signup-btn"
                        type="submit"
                        disabled={isSubmittingAssessment}
                      >
                        {isSubmittingAssessment
                          ? 'Submitting...'
                          : 'Submit Assessment'}
                      </button>
                    </form>
                  )}

                  {assessmentMessage && (
                    <p
                      className="register-message"
                      role="status"
                    >
                      {assessmentMessage}
                    </p>
                  )}

                  {assessmentResult && (
                    <div
                      style={{
                        marginTop: '14px',
                        padding: '16px',
                        borderRadius: '12px',
                        background: assessmentResult.passed
                          ? '#ecfdf5'
                          : '#fff7ed'
                      }}
                    >
                      <h4>
                        {assessmentResult.score == null
                          ? 'PASS — Certificate already issued'
                          : `${assessmentResult.result} — ${assessmentResult.score}/100`}
                      </h4>

                      <p>{assessmentResult.message}</p>

                      {assessmentResult.certificate && (
                        <button
                          className="signup-btn"
                          type="button"
                          onClick={() =>
                            downloadCertificate(
                              assessmentResult.certificate
                            )
                          }
                        >
                          Download PDF Certificate
                        </button>
                      )}

                      {!assessmentResult.passed && (
                        <button
                          className="signup-btn"
                          type="button"
                          onClick={() => {
                            setAssessmentResult(null)
                            setAssessmentAnswers({})
                            setAssessmentQuestions([])
                            setAssessmentMessage(
                              'Click Start Assessment to try again.'
                            )
                          }}
                        >
                          Retry Assessment
                        </button>
                      )}
                    </div>
                  )}
                </div>
              </>
            )}
          </div>
        </div>
      )}

      {/* Registration Popup */}
      {showRegister && (
        <div className="modal-overlay">
          <div className="course-modal register-modal">
            <button
              className="modal-close"
              onClick={() => {
                setShowRegister(false)
                setRegisterMessage('')
              }}
            >
              ✕
            </button>

            <h2>Create Your Account</h2>

            <p>
              Join LearnSphere and start learning today!
            </p>

            <form onSubmit={handleRegister}>
              <label>Full Name</label>

              <input
                type="text"
                placeholder="Enter your full name"
                value={student.name}
                onChange={(event) =>
                  setStudent({
                    ...student,
                    name: event.target.value
                  })
                }
                required
              />

              <label>Account Type</label>

              <select
                value={student.role}
                onChange={(event) =>
                  setStudent({
                    ...student,
                    role: event.target.value
                  })
                }
              >
                <option value="student">Student</option>
                <option value="instructor">Instructor</option>
              </select>

              <label>Email Address</label>

              <input
                type="email"
                placeholder="Enter your email"
                value={student.email}
                onChange={(event) =>
                  setStudent({
                    ...student,
                    email: event.target.value
                  })
                }
                required
              />

              <label>Password</label>

              <input
                type="password"
                placeholder="Create password"
                value={student.password}
                onChange={(event) =>
                  setStudent({
                    ...student,
                    password: event.target.value
                  })
                }
                required
              />

              <label>Confirm Password</label>

              <input
                type="password"
                placeholder="Confirm password"
                value={student.confirmPassword}
                onChange={(event) =>
                  setStudent({
                    ...student,
                    confirmPassword: event.target.value
                  })
                }
                required
              />

              <button
                type="submit"
                className="signup-btn register-submit"
                disabled={isRegistering}
              >
                {isRegistering
                  ? 'Registering...'
                  : 'Register Now'}
              </button>

              {registerMessage && (
                <p className="register-message">
                  {registerMessage}
                </p>
              )}
            </form>

            <p className="login-text">
              Already have an account?

              <button
                type="button"
                onClick={() => {
                  setShowRegister(false)
                  setShowLogin(true)
                  setRegisterMessage('')
                  setLoginMessage('')
                }}
              >
                Login
              </button>
            </p>
          </div>
        </div>
      )}

      {/* Login Popup */}
      {showLogin && (
        <div className="modal-overlay">
          <div className="course-modal register-modal">
            <button
              className="modal-close"
              onClick={() => {
                setShowLogin(false)
                setLoginMessage('')
              }}
            >
              ✕
            </button>

            <h2>Welcome Back!</h2>

            <p>
              Login to continue your learning journey.
            </p>

            <form onSubmit={handleLogin}>
              <label>Email Address</label>

              <input
                type="email"
                placeholder="Enter your email"
                value={loginData.email}
                onChange={(event) =>
                  setLoginData({
                    ...loginData,
                    email: event.target.value
                  })
                }
                required
              />

              <label>Password</label>

              <input
                type={showPassword ? 'text' : 'password'}
                placeholder="Enter your password"
                value={loginData.password}
                onChange={(event) =>
                  setLoginData({
                    ...loginData,
                    password: event.target.value
                  })
                }
                required
              />

              <label className="password-toggle">
                <input
                  type="checkbox"
                  checked={showPassword}
                  onChange={(event) =>
                    setShowPassword(event.target.checked)
                  }
                />
                Show Password
              </label>

              <button
                type="submit"
                className="signup-btn register-submit"
                disabled={isLoggingIn}
              >
                {isLoggingIn ? 'Logging in...' : 'Login Now'}
              </button>

              {loginMessage && (
                <p className="register-message">
                  {loginMessage}
                </p>
              )}
            </form>

            <p className="login-text">
              New to LearnSphere?

              <button
                type="button"
                onClick={() => {
                  setShowLogin(false)
                  setShowRegister(true)
                  setLoginMessage('')
                  setRegisterMessage('')
                }}
              >
                Register
              </button>
            </p>
          </div>
        </div>
      )}

      {/* Footer */}
      <footer className="footer">
        <a className="brand footer-brand" href="#">
          <span className="brand-icon">L</span>
          LearnSphere
        </a>

        <p>
          © 2026 LearnSphere. Learn today, lead tomorrow.
        </p>
      </footer>
    </div>
  )
}

export default App
