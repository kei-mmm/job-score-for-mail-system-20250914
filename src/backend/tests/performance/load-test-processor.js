const crypto = require('crypto');

module.exports = {
  // Generate random string for unique test data
  generateRandomString: function(context, events, done) {
    context.vars.randomString = () => {
      return crypto.randomBytes(8).toString('hex');
    };
    return done();
  },

  // Set authentication token for requests
  setAuthToken: function(context, events, done) {
    // Extract token from login response
    if (context.vars.authToken) {
      context.vars.authHeader = `Bearer ${context.vars.authToken}`;
    }
    return done();
  },

  // Log performance metrics
  logPerformanceMetrics: function(context, events, done) {
    const responseTime = context.vars.responseTime;
    const statusCode = context.vars.statusCode;

    if (responseTime > 2000) {
      console.log(`Slow response detected: ${responseTime}ms (Status: ${statusCode})`);
    }

    return done();
  },

  // Generate test user data
  generateUserData: function(context, events, done) {
    const timestamp = Date.now();
    const random = Math.floor(Math.random() * 10000);

    context.vars.testUser = {
      email: `loadtest_${timestamp}_${random}@example.com`,
      password: 'LoadTest123!',
      age_range: ['20-24', '25-29', '30-34', '35-39'][Math.floor(Math.random() * 4)],
      gender: ['男性', '女性'][Math.floor(Math.random() * 2)]
    };

    return done();
  },

  // Generate job application data
  generateApplicationData: function(context, events, done) {
    const coverLetters = [
      'この求人に強い興味を持ち、応募させていただきます。',
      'ぜひ貴社で働かせていただきたく、応募いたします。',
      '自分のスキルを活かして貢献したいと思います。',
      '新しい挑戦として、こちらの求人に応募いたします。',
      '長期的に貴社で成長していきたいと考えています。'
    ];

    context.vars.applicationData = {
      cover_letter: coverLetters[Math.floor(Math.random() * coverLetters.length)],
      resume_url: 'https://example.com/resume.pdf'
    };

    return done();
  },

  // Track custom metrics
  trackCustomMetrics: function(context, events, done) {
    events.emit('counter', 'custom.requests.total', 1);

    if (context.vars.$statusCode === 200) {
      events.emit('counter', 'custom.requests.success', 1);
    } else {
      events.emit('counter', 'custom.requests.error', 1);
    }

    return done();
  },

  // Simulate realistic user behavior
  simulateUserThinking: function(context, events, done) {
    // Random think time between 1-5 seconds
    const thinkTime = Math.floor(Math.random() * 4000) + 1000;
    setTimeout(() => {
      return done();
    }, thinkTime);
  },

  // Check response health
  checkResponseHealth: function(context, events, done) {
    const response = context.vars.response;

    if (response) {
      try {
        const data = JSON.parse(response);

        // Check for specific error patterns
        if (data.error || data.detail) {
          events.emit('counter', 'custom.errors.application', 1);
          console.log(`Application error detected: ${data.error || data.detail}`);
        }

        // Check for performance indicators
        if (data.query_time && data.query_time > 1000) {
          events.emit('counter', 'custom.performance.slow_query', 1);
        }

      } catch (e) {
        // Invalid JSON response
        events.emit('counter', 'custom.errors.invalid_json', 1);
      }
    }

    return done();
  },

  // Setup test data
  setupTestData: function(context, events, done) {
    // This would typically set up test data in the database
    // For now, we'll just set some context variables

    context.vars.testJobIds = [1, 2, 3, 4, 5];
    context.vars.testCompanyIds = [1, 2, 3];
    context.vars.testOccupationIds = [1, 2, 3, 4, 5];

    return done();
  },

  // Cleanup after test
  cleanupTestData: function(context, events, done) {
    // This would typically clean up test data
    console.log('Load test completed for user session');
    return done();
  }
};