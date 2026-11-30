// Allure Report 3 (npm package: allure), not the Java-based Allure 2 CLI.
export default {
  name: 'BriefCam RMS | Automation Results',
  output: './artifacts/allure-report',
  plugins: {
    awesome: {
      options: {
        reportName: 'BriefCam RMS | Automation Results',
        singleFile: true,
        reportLanguage: 'en',
        open: false,
        publish: false,
      },
    },
  },
};
