package main

import (
	"github.com/gin-gonic/gin"
	"github.com/swaggo/gin-swagger"
	"github.com/swaggo/gin-swagger/swaggerFiles"

	docs "gin_server/docs"
)

// @title Hello API
// @version 1.0
// @description Simple API with greeting endpoints
// @termsOfService http://swagger.io/terms/

// @contact.name API Support
// @contact.url http://www.example.com/support
// @contact.email support@example.com

// @license.name Apache 2.0
// @license.url http://www.apache.org/licenses/LICENSE-2.0.html

// @host localhost:8080
// @BasePath /

// @Summary Greeting
// @Description Returns a greeting message
// @Tags greeting
// @Accept json
// @Produce json
// @Param name query string false "Name to greet"
// @Success 200 {object} HelloResponse
// @Router /hello [get]
func helloHandler(c *gin.Context) {
	name := c.DefaultQuery("name", "World")
	c.JSON(200, gin.H{"message": "Hello, " + name})
}

// @name HelloResponse
type HelloResponse struct {
	Message string `json:"message"`
}

func main() {
	gin.SetMode(gin.ReleaseMode)
	r := gin.New()
	r.Use(gin.Recovery())
	r.GET("/hello", helloHandler)
	r.GET("/swagger/*any", ginSwagger.WrapHandler(swaggerFiles.Handler))
	_ = docs.SwaggerInfo
	if err := r.Run(":8080"); err != nil {
		panic(err)
	}
}
