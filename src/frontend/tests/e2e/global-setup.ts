import { chromium, FullConfig } from '@playwright/test';

async function globalSetup(config: FullConfig) {
  console.log('🚀 Starting global setup...');

  // Browser for setup tasks
  const browser = await chromium.launch();
  const page = await browser.newPage();

  try {
    // Wait for the application to be ready
    console.log('⏳ Waiting for application to be ready...');

    // Health check with retries
    let retries = 30;
    let healthy = false;

    while (retries > 0 && !healthy) {
      try {
        await page.goto('http://localhost:3000');
        await page.waitForSelector('body', { timeout: 5000 });
        console.log('✅ Frontend is ready');

        // Check backend health
        const response = await page.request.get('http://localhost:8000/health');
        if (response.ok()) {
          console.log('✅ Backend is ready');
          healthy = true;
        } else {
          throw new Error('Backend not healthy');
        }
      } catch (error) {
        console.log(`⏳ Waiting... (${retries} retries left)`);
        retries--;
        await page.waitForTimeout(2000);
      }
    }

    if (!healthy) {
      throw new Error('❌ Application failed to start within timeout');
    }

    // Create test user account if needed
    try {
      console.log('👤 Setting up test user...');

      const registerResponse = await page.request.post('http://localhost:8000/api/v1/auth/register', {
        data: {
          email: 'testuser@example.com',
          password: 'TestPass123!',
          age_range: '25-29',
          gender: '男性'
        }
      });

      if (registerResponse.ok()) {
        console.log('✅ Test user created successfully');
      } else {
        console.log('ℹ️ Test user may already exist');
      }
    } catch (error) {
      console.log('ℹ️ Test user setup skipped');
    }

    // Seed test data if needed
    try {
      console.log('🌱 Seeding test data...');

      // Create some test jobs, companies, etc.
      // This would typically call database seeding endpoints
      await page.request.post('http://localhost:8000/api/v1/test/seed', {
        data: {
          jobs: 10,
          companies: 5,
          users: 3
        }
      });

      console.log('✅ Test data seeded successfully');
    } catch (error) {
      console.log('ℹ️ Test data seeding skipped (endpoint may not exist)');
    }

    console.log('🎉 Global setup completed successfully!');

  } catch (error) {
    console.error('❌ Global setup failed:', error);
    throw error;
  } finally {
    await browser.close();
  }
}

export default globalSetup;